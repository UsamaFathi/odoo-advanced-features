Smart Many2one for Odoo 19
==========================

``SmartMany2one`` is a native ``fields.Many2one`` subclass for Odoo 19. It
adds a record-aware dynamic domain, explicit domain dependencies, an
invalid-value policy, and optional server-side business-domain enforcement.

Python declaration::

    employee_id = fields.SmartMany2one(
        "hr.employee",
        string="Employee",
        domain=[("active", "=", True)],
        dynamic_domain="_get_employee_domain",
        domain_depends=["department_id", "company_id"],
        invalid_value="clear",
        enforce_domain=True,
    )

Use the dedicated widget in editable views::

    <field name="employee_id" widget="smart_many2one"/>

The internal field type remains ``many2one``. Storage, foreign keys, reads,
writes, searches, computed and related behavior, access rights, record rules,
onchange handling, and Odoo 19's ``web_name_search`` autocomplete therefore
continue through native paths.

The default invalid-value policy is ``clear``. The ``warn`` policy keeps the
value and shows a compact warning. The ``keep`` policy treats the domain as
selection guidance. Regardless of the client policy, ``enforce_domain=True``
rejects invalid create and write operations.
