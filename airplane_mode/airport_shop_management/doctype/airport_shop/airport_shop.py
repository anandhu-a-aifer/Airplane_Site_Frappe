import frappe
from frappe import _
from frappe.model.document import Document


class AirportShop(Document):
    # begin: auto-generated types
    # This code is auto-generated. Do not modify anything in this block.

    from typing import TYPE_CHECKING

    if TYPE_CHECKING:
        from frappe.types import DF

        airport: DF.Link
        area: DF.Float
        floor: DF.Int
        shop_name: DF.Data
        shop_number: DF.Int
        shop_type: DF.Link
        status: DF.Literal["Available", "Occupied", "Maintenance"]
    # end: auto-generated types

    def validate(self):
        self.validate_shop_number()
        self.validate_area()
        self.validate_duplicate_shop()

    def validate_shop_number(self):
        if self.shop_number is None or self.shop_number <= 0:
            frappe.throw(_("Shop Number must be greater than zero."))

    def validate_area(self):
        if self.area is None or self.area <= 0:
            frappe.throw(_("Shop Area must be greater than zero."))

    def validate_duplicate_shop(self):
        if not self.airport:
            return

        existing = frappe.db.exists(
            "Airport Shop",
            {
                "airport": self.airport,
                "shop_number": self.shop_number,
                "name": ["!=", self.name or ""]
            }
        )

        if existing:
            frappe.throw(
                _("Shop Number {0} already exists at this airport.")
                .format(self.shop_number)
            )
