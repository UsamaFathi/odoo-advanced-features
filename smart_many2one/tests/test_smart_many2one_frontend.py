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

    def test_module_description_in_odoo_apps(self):
        module = self.env["ir.module.module"].search([
            ("name", "=", "smart_many2one"),
        ], limit=1)
        self.assertTrue(module)
        description = module.description_html
        self.assertIn('id="smart-many2one-description"', description)
        self.assertIn(
            'src="/smart_many2one/static/description/cover.png"',
            description,
        )
        self.assertNotIn("<style", description.lower())

        self.browser_js(
            f"/odoo/action-base.open_module_tree/{module.id}",
            """
            const root = document.querySelector("#smart-many2one-description");
            const field = root?.closest(".o_field_html");
            const cover = root?.querySelector('img[src$="cover.png"]');
            if (!root || !field) {
                throw new Error("Smart Many2one description is missing from the Apps form");
            }
            if (!cover?.complete || !cover.naturalWidth) {
                throw new Error("Smart Many2one cover did not load");
            }
            if (root.getBoundingClientRect().width > field.getBoundingClientRect().width + 2) {
                throw new Error("Smart Many2one description overflows the Odoo HTML field");
            }
            if (root.scrollWidth > root.clientWidth + 2) {
                throw new Error("Smart Many2one description has horizontal overflow");
            }
            console.log("test successful");
            """,
            "document.querySelector('#smart-many2one-description img[src$=\"cover.png\"]')?.complete === true",
            login="admin",
            timeout=120,
        )
