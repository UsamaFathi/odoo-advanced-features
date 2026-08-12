from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestSmartMany2oneFrontend(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        company = cls.env.company
        cls.tour_department_a, cls.tour_department_b = cls.env["hr.department"].create(
            [
                {"name": "Tour Department A", "company_id": company.id},
                {"name": "Tour Department B", "company_id": company.id},
            ]
        )
        cls.tour_employee_a, cls.tour_employee_b = cls.env["hr.employee"].create(
            [
                {
                    "name": "Tour Employee A",
                    "department_id": cls.tour_department_a.id,
                    "company_id": company.id,
                },
                {
                    "name": "Tour Employee B",
                    "department_id": cls.tour_department_b.id,
                    "company_id": company.id,
                },
            ]
        )

    def test_smart_many2one_real_form_tour(self):
        self.start_tour(
            "/web",
            "smart_many2one_form_tour",
            login="admin",
            timeout=180,
        )
        record = self.env["smart.many2one.demo"].search(
            [("employee_id", "=", self.tour_employee_b.id)],
            limit=1,
        )
        self.assertTrue(record)
        self.assertEqual(record.department_id, self.tour_department_b)
