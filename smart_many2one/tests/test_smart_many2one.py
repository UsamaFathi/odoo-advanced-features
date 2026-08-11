from odoo import Command, fields
from odoo.exceptions import ValidationError
from odoo.osv import expression
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestSmartMany2one(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Demo = cls.env["smart.many2one.demo"]
        cls.company_a = cls.env.company
        cls.company_b = cls.env["res.company"].create({"name": "Smart Company B"})
        cls.department_a = cls.env["hr.department"].create(
            {"name": "Smart Department A", "company_id": cls.company_a.id}
        )
        cls.department_b = cls.env["hr.department"].create(
            {"name": "Smart Department B", "company_id": cls.company_a.id}
        )
        cls.department_company_b = cls.env["hr.department"].create(
            {"name": "Smart Department Company B", "company_id": cls.company_b.id}
        )
        cls.employee_a = cls.env["hr.employee"].create(
            {
                "name": "Smart Employee A",
                "department_id": cls.department_a.id,
                "company_id": cls.company_a.id,
            }
        )
        cls.employee_b = cls.env["hr.employee"].create(
            {
                "name": "Smart Employee B",
                "department_id": cls.department_b.id,
                "company_id": cls.company_a.id,
            }
        )
        cls.employee_company_b = cls.env["hr.employee"].create(
            {
                "name": "Smart Employee Company B",
                "department_id": cls.department_company_b.id,
                "company_id": cls.company_b.id,
            }
        )

    def _demo_values(self, **extra):
        values = {
            "name": "Smart test",
            "company_id": self.company_a.id,
            "department_id": self.department_a.id,
        }
        values.update(extra)
        return values

    def test_field_class_and_native_many2one_semantics(self):
        field = self.Demo._fields["employee_id"]
        self.assertIsInstance(field, fields.SmartMany2one)
        self.assertIsInstance(field, fields.Many2one)
        self.assertEqual(field.type, "many2one")
        self.assertEqual(field.column_type, ("int4", "int4"))
        self.assertEqual(field.comodel_name, "hr.employee")

        record = self.Demo.create(self._demo_values(employee_id=self.employee_a.id))
        self.assertEqual(record.employee_id, self.employee_a)
        self.assertEqual(self.Demo.search([("employee_id", "=", self.employee_a.id)]), record)
        self.assertEqual(record.copy().employee_id, self.employee_a)

    def test_database_column_is_native_many2one_integer(self):
        self.env.cr.execute(
            """
                SELECT data_type, udt_name
                  FROM information_schema.columns
                 WHERE table_name = %s AND column_name = %s
            """,
            (self.Demo._table, "employee_id"),
        )
        self.assertEqual(self.env.cr.fetchone(), ("integer", "int4"))

    def test_static_dynamic_and_combined_domains(self):
        field = self.Demo._fields["employee_id"]
        record = self.Demo.new(self._demo_values())
        static_domain = [("active", "=", True)]
        dynamic_domain = [
            ("department_id", "=", self.department_a.id),
            ("company_id", "=", self.company_a.id),
        ]
        company_domain = self.env["hr.employee"]._check_company_domain(self.company_a)

        self.assertEqual(field.get_static_domain(record), static_domain)
        self.assertEqual(
            field.get_dynamic_domain(record),
            expression.AND([dynamic_domain]),
        )
        self.assertEqual(
            field.get_effective_domain(record),
            expression.AND([static_domain, dynamic_domain, company_domain]),
        )

    def test_dynamic_domain_with_false_or_missing_dependencies(self):
        field = self.Demo._fields["employee_id"]
        record = self.Demo.new({"company_id": False, "department_id": False})
        self.assertEqual(field.get_dynamic_domain(record), [])

        defaulted_record = self.Demo.new({"department_id": False})
        self.assertEqual(
            field.get_dynamic_domain(defaulted_record),
            [("company_id", "=", self.company_a.id)],
        )

    def test_fields_get_metadata(self):
        description = self.Demo.fields_get(["employee_id"])["employee_id"]
        self.assertEqual(description["type"], "many2one")
        self.assertEqual(description["relation"], "hr.employee")
        self.assertTrue(description["smart_many2one"])
        self.assertTrue(description["dynamic_domain"])
        self.assertEqual(description["domain_depends"], ["department_id", "company_id"])
        self.assertEqual(description["invalid_value"], "clear")
        self.assertTrue(description["enforce_domain"])
        self.assertNotIn("_get_employee_domain", description.values())

    def test_form_view_payload_includes_smart_metadata(self):
        view = self.env.ref("smart_many2one.view_smart_many2one_demo_form")
        response = self.Demo.get_views([(view.id, "form")])
        description = response["models"][self.Demo._name]["fields"]["employee_id"]
        self.assertTrue(description["smart_many2one"])
        self.assertTrue(description["dynamic_domain"])
        self.assertEqual(description["domain_depends"], ["department_id", "company_id"])
        self.assertEqual(description["invalid_value"], "clear")
        self.assertTrue(description["enforce_domain"])

    def test_domain_endpoint_is_controlled(self):
        response = self.Demo.get_smart_many2one_domain(
            "employee_id",
            {
                "department_id": self.department_a.id,
                "company_id": self.company_a.id,
            },
            candidate_id=self.employee_a.id,
        )
        self.assertEqual(
            response["domain"],
            expression.AND([[
                ("department_id", "=", self.department_a.id),
                ("company_id", "=", self.company_a.id),
            ]]),
        )
        self.assertTrue(response["allowed"])

        response = self.Demo.get_smart_many2one_domain(
            "employee_id",
            {
                "department_id": self.department_b.id,
                "company_id": self.company_a.id,
            },
            candidate_id=self.employee_a.id,
        )
        self.assertFalse(response["allowed"])

        with self.assertRaises(ValidationError):
            self.Demo.get_smart_many2one_domain(
                "employee_id",
                {"name": "client cannot send undeclared values"},
            )
        with self.assertRaises(ValidationError):
            self.Demo.get_smart_many2one_domain("department_id")

    def test_enforcement_accepts_valid_create_and_write(self):
        record = self.Demo.create(self._demo_values(employee_id=self.employee_a.id))
        self.assertEqual(record.employee_id, self.employee_a)
        record.write(
            {
                "department_id": self.department_b.id,
                "employee_id": self.employee_b.id,
            }
        )
        self.assertEqual(record.department_id, self.department_b)
        self.assertEqual(record.employee_id, self.employee_b)

    def test_create_enforcement_rejects_invalid_and_false_is_allowed(self):
        with self.assertRaisesRegex(ValidationError, "business criteria"):
            self.Demo.create(self._demo_values(employee_id=self.employee_b.id))

        record = self.Demo.create(self._demo_values(employee_id=False))
        self.assertFalse(record.employee_id)

    def test_write_enforcement_rejects_value_and_dependency_changes_atomically(self):
        record = self.Demo.create(self._demo_values(employee_id=self.employee_a.id))
        with self.assertRaises(ValidationError):
            record.write({"employee_id": self.employee_b.id})
        record.invalidate_recordset()
        self.assertEqual(record.employee_id, self.employee_a)

        with self.assertRaises(ValidationError):
            record.write({"department_id": self.department_b.id})
        record.invalidate_recordset()
        self.assertEqual(record.department_id, self.department_a)
        self.assertEqual(record.employee_id, self.employee_a)

    def test_enforcement_false_preserves_normal_write_behavior(self):
        record = self.Demo.create(
            self._demo_values(
                warning_employee_id=self.employee_a.id,
                kept_employee_id=self.employee_a.id,
            )
        )
        record.write(
            {
                "department_id": self.department_b.id,
                "warning_employee_id": self.employee_a.id,
                "kept_employee_id": self.employee_a.id,
            }
        )
        self.assertEqual(record.warning_employee_id, self.employee_a)
        self.assertEqual(record.kept_employee_id, self.employee_a)

    def test_company_aware_domain(self):
        with self.assertRaises(ValidationError):
            self.Demo.create(
                self._demo_values(
                    employee_id=self.employee_company_b.id,
                )
            )

        record = self.Demo.with_company(self.company_b).create(
            {
                "name": "Company B test",
                "company_id": self.company_b.id,
                "department_id": self.department_company_b.id,
                "employee_id": self.employee_company_b.id,
            }
        )
        self.assertEqual(record.employee_id, self.employee_company_b)

    def test_archived_employee_is_rejected(self):
        self.employee_a.active = False
        with self.assertRaises(ValidationError):
            self.Demo.create(self._demo_values(employee_id=self.employee_a.id))

    def test_existing_value_is_rechecked_on_unrelated_write(self):
        record = self.Demo.create(self._demo_values(employee_id=self.employee_a.id))
        self.employee_a.active = False
        with self.assertRaises(ValidationError):
            record.write({"name": "Cannot silently preserve an invalid employee"})
        record.invalidate_recordset()
        self.assertEqual(record.name, "Smart test")

    def test_normal_name_search_uses_effective_domain(self):
        field = self.Demo._fields["employee_id"]
        record = self.Demo.new(self._demo_values())
        results = self.env["hr.employee"].name_search(
            name="Smart Employee",
            args=field.get_effective_domain(record),
        )
        self.assertEqual([employee_id for employee_id, _name in results], [self.employee_a.id])

    def test_record_rules_remain_authoritative(self):
        user = self.env["res.users"].create(
            {
                "name": "Smart Field User",
                "login": "smart_field_user",
                "company_id": self.company_a.id,
                "company_ids": [Command.set([self.company_a.id])],
                "groups_id": [
                    Command.set(
                        [
                            self.env.ref("base.group_user").id,
                            self.env.ref("hr.group_hr_user").id,
                        ]
                    )
                ],
            }
        )
        self.env["ir.rule"].create(
            {
                "name": "Smart employee test rule",
                "model_id": self.env["ir.model"]._get_id("hr.employee"),
                "domain_force": repr([("id", "!=", self.employee_a.id)]),
                "groups": [Command.link(self.env.ref("hr.group_hr_user").id)],
            }
        )
        record = self.Demo.create(self._demo_values())
        user_record = record.with_user(user)
        field = user_record._fields["employee_id"]
        self.assertFalse(field.is_value_allowed(user_record, self.employee_a.id))
