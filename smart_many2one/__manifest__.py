{
    "name": "Smart Many2one",
    "summary": "Reusable dynamic domains and optional server enforcement for Many2one fields",
    "version": "19.0.1.0.0",
    "category": "Technical",
    "author": "Usama Fathi",
    "license": "LGPL-3",
    "depends": [
        "hr",
        "web",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/demo_views.xml",
    ],
    "images": [
        "static/description/cover.png",
    ],
    "assets": {
        "web.assets_backend": [
            "smart_many2one/static/src/fields/smart_many2one.js",
            "smart_many2one/static/src/fields/smart_many2one.xml",
        ],
        "web.assets_unit_tests": [
            "smart_many2one/static/tests/smart_many2one.test.js",
        ],
        "web.assets_tests": [
            "smart_many2one/static/tests/tours/smart_many2one_tour.js",
        ],
    },
    "application": False,
    "installable": True,
}
