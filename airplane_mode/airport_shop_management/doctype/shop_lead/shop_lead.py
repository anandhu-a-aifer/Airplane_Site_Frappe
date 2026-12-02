import frappe
from frappe.model.document import Document


class ShopLead(Document):
    def validate(self):
        if self.is_new():
            status = frappe.db.get_value("Airport Shop", self.shop, "status")
            if status != "Available":
                frappe.throw("This shop is not available for rent.")