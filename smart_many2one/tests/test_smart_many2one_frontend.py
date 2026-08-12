from odoo.tests import HttpCase, tagged


def _hoot_error_checker(message):
    return "[HOOT]" not in message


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

    @staticmethod
    def _hoot_hash(value):
        result = 0
        for character in value:
            result = ((result << 5) - result + ord(character)) & 0xFFFFFFFF
        return f"{result:08x}"

    def test_smart_many2one_frontend_unit_suite(self):
        suite_id = self._hoot_hash("@smart_many2one/smart_many2one")
        self.browser_js(
            "/web/tests"
            f"?headless&loglevel=2&preset=desktop&timeout=15000&id={suite_id}",
            "",
            "",
            login="admin",
            timeout=300,
            success_signal="[HOOT] Test suite succeeded",
            error_checker=_hoot_error_checker,
        )

    def test_smart_many2one_real_form_tour(self):
        self.start_tour(
            "/odoo",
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
