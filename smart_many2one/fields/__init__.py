from odoo import fields as odoo_fields

from .smart_many2one import SmartMany2one


# Expose the addon field through the standard public declaration API:
# fields.SmartMany2one(...).  The class deliberately keeps the core
# ``many2one`` type so every ORM code path continues to treat it as a native
# Many2one.
odoo_fields.SmartMany2one = SmartMany2one

__all__ = ["SmartMany2one"]
