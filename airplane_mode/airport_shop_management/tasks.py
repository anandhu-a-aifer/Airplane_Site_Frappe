
import frappe
import calendar

from datetime import date
from frappe.utils import getdate, get_first_day, get_last_day, nowdate


def generate_monthly_rent_payments():
    today = getdate(nowdate())
    month_start = get_first_day(today)
    month_end = get_last_day(today)

    leases = frappe.get_all(
        "Shop Lease",
        filters={
            "docstatus": 1,
            "lease_status": "Active"
        },
        fields=[
            "name",
            "shop",
            "tenant",
            "monthly_rent",
            "lease_start_date",
            "lease_end_date"
        ]
    )

    created_count = 0

    for lease in leases:
        if lease.lease_start_date:
            if getdate(lease.lease_start_date) > month_end:
                continue

        if lease.lease_end_date:
            if getdate(lease.lease_end_date) < month_start:
                continue

        existing = frappe.db.exists(
            "Rent Payment",
            {
                "shop_lease": lease.name,
                "payment_month": [
                    "between",
                    [month_start, month_end]
                ],
                "docstatus": ["!=", 2]
            }
        )

        if existing:
            continue

        payment = frappe.get_doc({
            "doctype": "Rent Payment",
            "shop_lease": lease.name,
            "shop": lease.shop,
            "tenant": lease.tenant,
            "payment_month": month_start,
            "amount": lease.monthly_rent,
            "payment_status": "Pending"
        })

        payment.insert(ignore_permissions=True)
        created_count += 1

    frappe.db.commit()

    frappe.logger().info(
        f"Monthly rent generation completed. Created {created_count} payment records."
    )


def send_overdue_rent_reminders():
    settings = frappe.get_single("Airport Rent Settings")

    if not settings.enable_rent_reminders:
        frappe.logger().info("Rent reminders are disabled.")
        return

    today = getdate(nowdate())

    pending_payments = frappe.get_all(
        "Rent Payment",
        filters={
            "payment_status": "Pending",
            "docstatus": ["!=", 2]
        },
        fields=[
            "name",
            "shop_lease",
            "tenant",
            "payment_month",
            "amount"
        ]
    )

    sent_count = 0

    for payment in pending_payments:
        lease = frappe.db.get_value(
            "Shop Lease",
            payment.shop_lease,
            ["payment_due_day"],
            as_dict=True
        )

        if not lease or not lease.payment_due_day:
            continue

        payment_month = getdate(payment.payment_month)

        last_day = calendar.monthrange(
            payment_month.year,
            payment_month.month
        )[1]

        due_day = min(int(lease.payment_due_day), last_day)

        due_date = date(
            payment_month.year,
            payment_month.month,
            due_day
        )

        if today <= due_date:
            continue

        tenant = frappe.db.get_value(
            "Tenant",
            payment.tenant,
            ["tenant_name", "email"],
            as_dict=True
        )

        if not tenant or not tenant.email:
            frappe.logger().warning(
                f"No email address found for tenant: {payment.tenant}"
            )
            continue

        subject = "Overdue Airport Shop Rent Payment"

        message = f"""
        <h3>Rent Payment Reminder</h3>
        <p>Dear {frappe.utils.escape_html(tenant.tenant_name)},</p>
        <p>Your airport shop rent payment is overdue.</p>
        <p><b>Payment Details:</b></p>
        <ul>
            <li>Payment Reference: {payment.name}</li>
            <li>Payment Month: {payment_month.strftime('%B %Y')}</li>
            <li>Amount Due: {payment.amount}</li>
            <li>Due Date: {due_date.strftime('%d-%m-%Y')}</li>
        </ul>
        <p>Please make your rent payment as soon as possible.</p>
        <p>Thank you.</p>
        """

        try:
            frappe.sendmail(
                recipients=[tenant.email],
                subject=subject,
                message=message,
                reference_doctype="Rent Payment",
                reference_name=payment.name,
                now=True
            )

            frappe.db.set_value(
                "Rent Payment",
                payment.name,
                "payment_status",
                "Overdue"
            )

            sent_count += 1

        except Exception:
            frappe.log_error(
                frappe.get_traceback(),
                f"Rent Reminder Failed: {payment.name}"
            )

    frappe.db.commit()

    frappe.logger().info(
        f"Overdue rent reminders sent: {sent_count}"
    )


# --------------------------------------------------
# FLIGHT GATE NUMBER BACKGROUND JOB
# --------------------------------------------------

def update_ticket_gate_numbers(flight_name, new_gate_number):
    tickets = frappe.get_all(
        "Airplane Tickets",
        filters={"flight": flight_name},
        pluck="name"
    )

    for ticket in tickets:
        frappe.db.set_value(
            "Airplane Tickets",
            ticket,
            "gate_number",
            new_gate_number,
            update_modified=False
        )

    frappe.logger().info(
        f"Updated gate number for {len(tickets)} tickets "
        f"for flight {flight_name}"
    )


def check_flight_gate_change(doc, method=None):
    old_doc = doc.get_doc_before_save()

    if not old_doc:
        return

    if old_doc.gate_number != doc.gate_number:
        frappe.enqueue(
            "airplane_mode.airport_shop_management.tasks.update_ticket_gate_numbers",
            queue="long",
            enqueue_after_commit=True,
            flight_name=doc.name,
            new_gate_number=doc.gate_number
        )
