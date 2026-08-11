import ast

from odoo import _
from odoo.exceptions import ValidationError
from odoo.fields import Many2one, SENTINEL, determine
from odoo.osv import expression
from odoo.tools.safe_eval import safe_eval


class SmartMany2one(Many2one):
    """A native Many2one with an explicit, record-aware business domain.

    The class intentionally inherits ``type = "many2one"``.  Odoo's ORM and
    web relational model both have type-specific Many2one branches, so changing
    the type string from an addon would break otherwise standard behavior.
    """

    dynamic_domain = None
    domain_depends = ()
    invalid_value = "clear"
    enforce_domain = False

    _INVALID_VALUE_POLICIES = frozenset({"clear", "warn", "keep"})

    def __init__(
        self,
        comodel_name=SENTINEL,
        string=SENTINEL,
        dynamic_domain=SENTINEL,
        domain_depends=SENTINEL,
        invalid_value=SENTINEL,
        enforce_domain=SENTINEL,
        **kwargs,
    ):
        super().__init__(
            comodel_name=comodel_name,
            string=string,
            dynamic_domain=dynamic_domain,
            domain_depends=domain_depends,
            invalid_value=invalid_value,
            enforce_domain=enforce_domain,
            **kwargs,
        )

    def _setup_attrs(self, model_class, name):
        super()._setup_attrs(model_class, name)
        self.domain_depends = tuple(self.domain_depends or ())
        self.enforce_domain = bool(self.enforce_domain)

        if self.invalid_value not in self._INVALID_VALUE_POLICIES:
            raise ValueError(
                f"Field {model_class._name}.{name} has invalid invalid_value "
                f"policy {self.invalid_value!r}; expected clear, warn, or keep"
            )
        if self.dynamic_domain is not None and not (
            isinstance(self.dynamic_domain, str) or callable(self.dynamic_domain)
        ):
            raise TypeError(
                f"Field {model_class._name}.{name} dynamic_domain must be a "
                "method name, a callable, or None"
            )
        if not all(isinstance(dependency, str) and dependency for dependency in self.domain_depends):
            raise TypeError(
                f"Field {model_class._name}.{name} domain_depends must contain "
                "non-empty field names"
            )
        dotted = [dependency for dependency in self.domain_depends if "." in dependency]
        if dotted:
            raise ValueError(
                f"Field {model_class._name}.{name} domain_depends only supports "
                f"direct field names, got {dotted!r}"
            )

    def setup_nonrelated(self, model):
        super().setup_nonrelated(model)
        self._setup_smart_many2one(model)

    def setup_related(self, model):
        super().setup_related(model)
        self._setup_smart_many2one(model)

    def _setup_smart_many2one(self, model):
        missing = [name for name in self.domain_depends if name not in model._fields]
        if missing:
            raise ValueError(
                f"Field {self} has unknown domain dependencies: {', '.join(missing)}"
            )
        if isinstance(self.dynamic_domain, str):
            method = getattr(model, self.dynamic_domain, None)
            if not callable(method):
                raise ValueError(
                    f"Field {self} references missing dynamic domain method "
                    f"{self.dynamic_domain!r}"
                )

    @property
    def _description_dynamic_domain(self):
        """Expose capability, never the configured Python method name."""
        return bool(self.dynamic_domain)

    @property
    def _description_domain_depends(self):
        return list(self.domain_depends)

    _description_invalid_value = property(lambda self: self.invalid_value)
    _description_enforce_domain = property(lambda self: self.enforce_domain)
    _description_smart_many2one = property(lambda self: True)

    def _domain_eval_value(self, record, field_name):
        field = record._fields[field_name]
        value = record[field_name]
        if field.type == "many2one":
            return value.id
        if field.type in ("one2many", "many2many"):
            return value.ids
        return value

    def _get_domain_eval_context(self, record, domain):
        """Build the small context used by string-valued standard domains.

        Static domains are trusted server declarations, but their field values
        normally come from the browser eval context.  Resolve only actual names
        referenced by the expression rather than reading every model field.
        """
        eval_context = {
            "context": dict(record.env.context),
            "uid": record.env.uid,
            "user": record.env.user,
            "allowed_company_ids": record.env.companies.ids,
            "current_company_id": record.env.company.id,
            "id": record._origin.id or False,
        }
        try:
            parsed_domain = ast.parse(domain, mode="eval")
        except (SyntaxError, TypeError) as error:
            raise ValidationError(
                _("The static domain configured on %(field)s is invalid: %(error)s", field=self, error=error)
            ) from error

        names = {node.id for node in ast.walk(parsed_domain) if isinstance(node, ast.Name)}
        for name in names & record._fields.keys():
            eval_context[name] = self._domain_eval_value(record, name)
        return eval_context

    def _normalize_domain(self, domain, label):
        if domain in (None, False):
            return []
        if not isinstance(domain, (list, tuple)):
            raise ValidationError(
                _(
                    "The %(label)s for %(field)s must return a list or tuple domain.",
                    label=label,
                    field=self,
                )
            )
        try:
            normalized = expression.AND([domain])
        except (AssertionError, TypeError, ValueError) as error:
            raise ValidationError(
                _(
                    "The %(label)s for %(field)s is not a valid Odoo domain: %(error)s",
                    label=label,
                    field=self,
                    error=error,
                )
            ) from error
        return [] if normalized == [expression.TRUE_LEAF] else normalized

    def get_static_domain(self, record):
        """Return the standard Many2one domain evaluated for ``record``."""
        record.ensure_one()
        domain = self.domain
        if callable(domain):
            domain = domain(record)
        elif isinstance(domain, str):
            domain = safe_eval(domain, self._get_domain_eval_context(record, domain))
        return self._normalize_domain(domain, "static domain")

    def get_dynamic_domain(self, record):
        """Return the configured dynamic domain evaluated on ``record``."""
        record.ensure_one()
        if not self.dynamic_domain:
            return []
        domain = determine(self.dynamic_domain, record)
        return self._normalize_domain(domain, "dynamic domain")

    def _get_company_domain(self, record):
        if not self.check_company:
            return []
        comodel = record.env[self.comodel_name]
        if self.company_dependent:
            companies = record.env.company
        elif record._name == "res.company":
            companies = record
        elif "company_id" in record:
            companies = record.company_id
        elif "company_ids" in record:
            companies = record.company_ids
        else:
            return []
        return comodel._check_company_domain(companies)

    def get_effective_domain(self, record):
        """Return static AND dynamic AND native check-company domains.

        ACLs and record rules are deliberately not embedded in this returned
        value.  They are applied by the normal ``search``/``name_search`` call.
        """
        record.ensure_one()
        domains = [
            self.get_static_domain(record),
            self.get_dynamic_domain(record),
            self._get_company_domain(record),
        ]
        domains = [domain for domain in domains if domain]
        return expression.AND(domains) if domains else []

    def is_value_allowed(self, record, value):
        """Check ``value`` through a normal comodel search under current ACLs."""
        record.ensure_one()
        value_id = self.convert_to_write(value, record)
        if not value_id:
            return True
        domain = expression.AND(
            [self.get_effective_domain(record), [("id", "=", value_id)]]
        )
        return bool(record.env[self.comodel_name].search(domain, limit=1))
