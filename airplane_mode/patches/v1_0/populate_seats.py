
import frappe
import random


def execute():
    # Get all existing tickets without a seat assigned
    tickets = frappe.get_all(
        "Airplane Tickets",
        filters={"seat": ["is", "not set"]},
        pluck="name"
    )

    # Generate and assign random seats
    for ticket in tickets:
        number = random.randint(1, 99)
        alphabet = random.choice("ABCDE")

        seat = f"{number}{alphabet}"

        frappe.db.set_value(
            "Airplane Tickets",
            ticket,
            "seat",
            seat,
            update_modified=False
        )

    frappe.db.commit()
