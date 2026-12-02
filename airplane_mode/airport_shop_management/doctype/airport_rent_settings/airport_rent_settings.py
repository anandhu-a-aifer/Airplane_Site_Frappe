import frappe
from frappe import _
from frappe.model.document import Document


class AirportRentSettings(Document):

    def validate(self):
        self.validate_default_rent()

    def validate_default_rent(self):
        if self.default_rent_amount is not None:
            if self.default_rent_amount < 0:
                frappe.throw(
                    _("Default Rent Amount cannot be negative.")
                )

