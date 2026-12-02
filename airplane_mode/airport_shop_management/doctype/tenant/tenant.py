import frappe
from frappe import _
from frappe.model.document import Document


class Tenant(Document):
    def validate(self):
        self.validate_tenant_name()

    def validate_tenant_name(self):
        if not self.tenant_name or not self.tenant_name.strip():
            frappe.throw(_("Tenant Name is required."))
