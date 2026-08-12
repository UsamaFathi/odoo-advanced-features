from odoo import fields as odoo_fields

from .smart_many2one import SmartMany2one


# Public declaration API: fields.SmartMany2one(...). The internal type stays
# ``many2one`` so Odoo 19's native ORM and relational web paths remain intact.
odoo_fields.SmartMany2one = SmartMany2one

__all__ = ["SmartMany2one"]
