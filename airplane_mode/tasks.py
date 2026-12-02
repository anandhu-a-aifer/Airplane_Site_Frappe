import frappe

def update_ticket_gate_numbers(flight_name, gate_number):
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
            gate_number,
            update_modified=False
        )