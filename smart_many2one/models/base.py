from odoo import _, api, models, tools
from odoo.exceptions import MissingError, ValidationError

from ..fields import SmartMany2one


class Base(models.AbstractModel):
    _inherit = "base"

    @api.model
    def _get_view_field_attributes(self):
        """Include SmartMany2one metadata in Odoo's view-loading payload."""
        return super()._get_view_field_attributes() + [
            "smart_many2one",
            "dynamic_domain",
            "domain_depends",
            "invalid_value",
            "enforce_domain",
        ]

    @api.model
    @tools.ormcache()
    def _get_enforced_smart_many2one_fields(self):
        return tuple(
            field
            for field in self._fields.values()
            if isinstance(field, SmartMany2one) and field.enforce_domain
        )

    def _validate_smart_many2one_fields(self, smart_fields):
        for record in self:
            for field in smart_fields:
                value = record[field.name]
                if value and not field.is_value_allowed(record, value):
                    raise ValidationError(
                        _(
                            "The selected value (ID %(value_id)s) for %(field)s "
                            "does not match the current business criteria.",
                            value_id=value.id,
                            field=field.string,
                        )
                    )

    @api.model_create_multi
    def create(self, vals_list):
        smart_fields = self._get_enforced_smart_many2one_fields()
        if not smart_fields:
            return super().create(vals_list)
        # Keep validation atomic even when an in-process caller catches the
        # ValidationError and continues using the surrounding transaction.
        with self.env.cr.savepoint():
            records = super().create(vals_list)
            records._validate_smart_many2one_fields(smart_fields)
            return records

    def write(self, vals):
        smart_fields = self._get_enforced_smart_many2one_fields()
        if not smart_fields:
            return super().write(vals)
        with self.env.cr.savepoint():
            result = super().write(vals)
            self._validate_smart_many2one_fields(smart_fields)
            return result

    @api.model
    def get_smart_many2one_domain(
        self,
        field_name,
        record_values=None,
        record_id=False,
        candidate_id=False,
    ):
        """Return one field's configured domain without arbitrary dispatch.

        The client supplies values only for the field's declared dependencies.
        The configured method name never crosses the RPC boundary.
        """
        field = self._fields.get(field_name)
        if not isinstance(field, SmartMany2one):
            raise ValidationError(
                _("Field %(field)s is not a SmartMany2one field.", field=field_name)
            )

        record_values = record_values or {}
        if not isinstance(record_values, dict):
            raise ValidationError(_("SmartMany2one record values must be a mapping."))
        unexpected = set(record_values) - set(field.domain_depends)
        if unexpected:
            raise ValidationError(
                _(
                    "Unexpected SmartMany2one dependency values: %(fields)s",
                    fields=", ".join(sorted(unexpected)),
                )
            )
        self.check_field_access_rights("read", record_values.keys())

        origin = self.browse()
        if record_id:
            if not isinstance(record_id, int):
                raise ValidationError(_("SmartMany2one record_id must be an integer."))
            origin = self.browse(record_id).exists()
            if not origin:
                raise MissingError(_("The source record no longer exists."))
            origin.check_access("read")
        else:
            self.browse().check_access("read")

        record = self.new(record_values, origin=origin)
        dynamic_domain = field.get_dynamic_domain(record)
        effective_domain = field.get_effective_domain(record)

        allowed = True
        if candidate_id:
            if not isinstance(candidate_id, int):
                raise ValidationError(_("SmartMany2one candidate_id must be an integer."))
            allowed = field.is_value_allowed(record, candidate_id)

        return {
            "domain": dynamic_domain,
            "effective_domain": effective_domain,
            "allowed": allowed,
        }
