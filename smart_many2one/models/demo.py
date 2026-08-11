from odoo import fields, models


class SmartMany2oneDemo(models.Model):
    _name = "smart.many2one.demo"
    _description = "Smart Many2one Demo"
    _order = "id desc"

    name = fields.Char(required=True, default="Smart Many2one Demo")
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
    )
    department_id = fields.Many2one(
        "hr.department",
        check_company=True,
    )
    employee_id = fields.SmartMany2one(
        "hr.employee",
        string="Employee",
        domain=[("active", "=", True)],
        dynamic_domain="_get_employee_domain",
        domain_depends=["department_id", "company_id"],
        invalid_value="clear",
        enforce_domain=True,
        check_company=True,
        help="Clears an invalid value in the form and rejects invalid server-side assignments.",
    )
    warning_employee_id = fields.SmartMany2one(
        "hr.employee",
        string="Advisory Employee",
        domain=[("active", "=", True)],
        dynamic_domain="_get_employee_domain",
        domain_depends=["department_id", "company_id"],
        invalid_value="warn",
        enforce_domain=False,
        check_company=True,
        help="Keeps an invalid value and shows a compact client-side warning.",
    )
    kept_employee_id = fields.SmartMany2one(
        "hr.employee",
        string="Selection-only Employee",
        domain=[("active", "=", True)],
        dynamic_domain="_get_employee_domain",
        domain_depends=["department_id", "company_id"],
        invalid_value="keep",
        enforce_domain=False,
        check_company=True,
        help="Uses the domain for suggestions but keeps an already selected value.",
    )

    def _get_employee_domain(self):
        self.ensure_one()
        domain = []
        if self.department_id:
            domain.append(("department_id", "=", self.department_id.id))
        if self.company_id:
            domain.append(("company_id", "=", self.company_id.id))
        return domain
