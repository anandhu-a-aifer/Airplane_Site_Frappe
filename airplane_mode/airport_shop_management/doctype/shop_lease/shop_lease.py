import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class ShopLease(Document):
    # begin: auto-generated types
    # This code is auto-generated. Do not modify anything in this block.

    from typing import TYPE_CHECKING

    if TYPE_CHECKING:
        from frappe.types import DF

        amended_from: DF.Link | None
        lease_end_date: DF.Date
        lease_start_date: DF.Date
        lease_status: DF.Literal["Draft", "Active", "Expired", "Terminated"]
        monthly_rent: DF.Currency
        payment_due_day: DF.Int
        shop: DF.Link
        tenant: DF.Link
    # end: auto-generated types

    def validate(self):
        self.set_default_rent()
        self.validate_lease_dates()
        self.validate_monthly_rent()
        self.validate_payment_due_day()
        self.validate_shop()
        self.validate_overlapping_lease()

    def validate_lease_dates(self):
        if self.lease_start_date and self.lease_end_date:
            if getdate(self.lease_end_date) < getdate(self.lease_start_date):
                frappe.throw(_("Lease End Date cannot be before Lease Start Date."))

    def validate_monthly_rent(self):
        if self.monthly_rent is None or self.monthly_rent <= 0:
            frappe.throw(_("Monthly Rent must be greater than zero."))

    def validate_payment_due_day(self):
        if not self.payment_due_day or not 1 <= self.payment_due_day <= 31:
            frappe.throw(_("Payment Due Day must be between 1 and 31."))

    def validate_shop(self):
        if not self.shop:
            frappe.throw(_("Please select an Airport Shop."))

        status = frappe.db.get_value("Airport Shop", self.shop, "status")

        if status == "Maintenance":
            frappe.throw(_("A shop under maintenance cannot be leased."))

    def validate_overlapping_lease(self):
        if not self.shop or not self.lease_start_date or not self.lease_end_date:
            return

        overlapping = frappe.get_all(
            "Shop Lease",
            filters={
                "shop": self.shop,
                "name": ["!=", self.name or ""],
                "lease_status": ["not in", ["Terminated", "Expired"]],
                "lease_start_date": ["<=", self.lease_end_date],
                "lease_end_date": [">=", self.lease_start_date],
                "docstatus": 1
            },
            fields=["name"],
            limit=1
        )

        if overlapping:
            frappe.throw(
                _("This shop already has an overlapping lease: {0}")
                .format(overlapping[0].name)
            )

    def before_submit(self):
        self.lease_status = "Active"

    def on_submit(self):
        frappe.db.set_value(
            "Airport Shop", self.shop, "status", "Occupied"
        )

    def on_cancel(self):
        other_active_lease = frappe.db.exists(
            "Shop Lease",
            {
                "shop": self.shop,
                "name": ["!=", self.name],
                "docstatus": 1,
                "lease_status": "Active"
            }
        )

        if not other_active_lease:
            frappe.db.set_value(
                "Airport Shop", self.shop, "status", "Available"
            )
    def set_default_rent(self):
        if not self.monthly_rent:
            settings = frappe.get_single("Airport Rent Settings")

            if settings.default_rent_amount:
                self.monthly_rent = settings.default_rent_amount