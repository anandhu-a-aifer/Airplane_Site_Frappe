import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, get_first_day, get_last_day


class RentPayment(Document):

    # begin: auto-generated types
    # This code is auto-generated. Do not modify anything in this block.

    from typing import TYPE_CHECKING

    if TYPE_CHECKING:
        from frappe.types import DF

        amount: DF.Currency
        payment_date: DF.Date | None
        payment_mode: DF.Literal["Cash", "BankTransfer", "UPI", "Cheque"]
        payment_month: DF.Date
        payment_status: DF.Literal["Pending", "Paid", "Overdue"]
        shop: DF.Link | None
        shop_lease: DF.Link
        tenant: DF.Link | None
    # end: auto-generated types

    def validate(self):
        self.validate_lease()
        self.populate_lease_details()
        self.validate_payment_month()
        self.validate_amount()
        self.validate_paid_payment()
        self.validate_duplicate_payment()

    def before_update_after_submit(self):
        self.validate_paid_payment()

    def validate_lease(self):
        if not self.shop_lease:
            frappe.throw(_("Please select a Shop Lease."))

        lease = frappe.db.get_value(
            "Shop Lease",
            self.shop_lease,
            [
                "shop",
                "tenant",
                "monthly_rent",
                "lease_start_date",
                "lease_end_date",
                "docstatus",
                "lease_status",
            ],
            as_dict=True,
        )

        if not lease:
            frappe.throw(_("Selected Shop Lease does not exist."))

        # True for new payments and when the lease is changed
        if self.has_value_changed("shop_lease"):
            if lease.docstatus != 1:
                frappe.throw(
                    _("Rent payments can only be recorded for submitted leases.")
                )

            if lease.lease_status != "Active":
                frappe.throw(_("Payments can only be recorded for Active leases."))

        self.lease = lease

    def populate_lease_details(self):
        if self.has_value_changed("shop_lease"):
            self.shop = self.lease.shop
            self.tenant = self.lease.tenant
            self.amount = self.lease.monthly_rent
        else:
            previous = self.get_doc_before_save()
            self.shop = previous.shop
            self.tenant = previous.tenant
            self.amount = previous.amount

    def validate_payment_month(self):
        if not self.payment_month:
            frappe.throw(_("Please select the Payment Month."))

        month = getdate(self.payment_month)

        if self.lease.lease_start_date:
            if month < get_first_day(self.lease.lease_start_date):
                frappe.throw(_("Payment Month cannot be before the lease period."))

        if self.lease.lease_end_date:
            if month > get_last_day(self.lease.lease_end_date):
                frappe.throw(_("Payment Month cannot be after the lease period."))

    def validate_amount(self):
        if self.amount is None or self.amount <= 0:
            frappe.throw(_("Payment Amount must be greater than zero."))

    def validate_paid_payment(self):
        if self.payment_status == "Paid":
            if not self.payment_date:
                frappe.throw(_("Payment Date is required for a Paid payment."))

            if getdate(self.payment_date) > getdate():
                frappe.throw(_("Payment Date cannot be in the future."))

    def validate_duplicate_payment(self):
        month = getdate(self.payment_month)

        existing = frappe.db.get_all(
            "Rent Payment",
            filters={
                "shop_lease": self.shop_lease,
                "payment_month": [
                    "between",
                    [get_first_day(month), get_last_day(month)],
                ],
                "name": ["!=", self.name or ""],
                "docstatus": ["!=", 2],
            },
            fields=["name"],
            limit=1,
        )

        if existing:
            frappe.throw(
                _("A rent payment already exists for this lease and month: {0}").format(
                    existing[0].name
                )
            )

    def on_update(self):
        self.queue_receipt_if_newly_paid()

    def on_update_after_submit(self):
        self.queue_receipt_if_newly_paid()

    def queue_receipt_if_newly_paid(self):
        if self.payment_status != "Paid":
            return

        previous = self.get_doc_before_save()

        if previous and previous.payment_status == "Paid":
            return

        # Runs only after the payment has been committed
        frappe.enqueue_doc(
            self.doctype,
            self.name,
            "send_receipt_email",
            queue="short",
            enqueue_after_commit=True,
        )

    def send_receipt_email(self):
        tenant = frappe.db.get_value(
            "Tenant",
            self.tenant,
            ["tenant_name", "email"],
            as_dict=True,
        )

        if not tenant or not tenant.email:
            frappe.log_error(
                title="Rent Receipt Email",
                message=f"No email found for tenant {self.tenant}",
            )
            return

        pdf = frappe.get_print(
            "Rent Payment",
            self.name,
            print_format="Airport Rent Payment Receipt",
            as_pdf=True,
        )

        frappe.sendmail(
            recipients=[tenant.email],
            subject=f"Rent Payment Receipt - {self.name}",
            message=f"""
                <p>Dear {frappe.utils.escape_html(tenant.tenant_name or "")},</p>
                <p>Your rent payment has been received successfully.</p>
                <p>Please find your payment receipt attached.</p>
                <p>Thank you.</p>
            """,
            attachments=[{"fname": f"{self.name}.pdf", "fcontent": pdf}],
            reference_doctype=self.doctype,
            reference_name=self.name,
        )