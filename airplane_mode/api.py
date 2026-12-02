import frappe
from frappe.rate_limiter import rate_limit
from frappe.utils import get_datetime, now_datetime

# Names must exactly match your Airplane Ticket Addon Type records
ADD_ON_PRICES = {
    "Extra Baggage": 1500,
    "In-Flight Meal": 500,
}


def has_departed(date, time):
    return get_datetime(f"{date} {time}") <= now_datetime()


def get_flight(name, for_update=False):
    f = frappe.get_doc("Airplane Flight", name, for_update=for_update)
    if (not f.is_published or f.status != "Scheduled"
            or has_departed(f.date_of_departure, f.time_of_departure)):
        frappe.throw("This flight is not available.")
    return f


def get_passenger(token):
    return frappe.cache.get_value(f"passenger:{token}")


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=60 * 60)
def save_passenger(first_name: str, date_of_birth: str, last_name: str | None = None):
    passenger = frappe.get_doc({
        "doctype": "Flight Passenger",
        "first_name": first_name,
        "last_name": last_name,
        "date_of_birth": date_of_birth,
    }).insert(ignore_permissions=True)

    token = frappe.generate_hash(length=32)
    frappe.cache.set_value(f"passenger:{token}", passenger.name, expires_in_sec=86400)

    return {"token": token, "name": passenger.get("full_name") or first_name}


@frappe.whitelist(allow_guest=True)
def get_booking_options(flight: str):
    f = get_flight(flight)
    return {
        "price": f.flight_price,
        "capacity": frappe.db.get_value("Airplane", f.airplane, "capacity"),
        "add_ons": ADD_ON_PRICES,
    }


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=60 * 60)
def book_flight(flight: str, token: str, seat: str, add_ons: str | list | None = None):
    passenger = get_passenger(token)
    if not passenger:
        return {"expired": True}

    f = get_flight(flight, for_update=True)

    if frappe.db.exists("Airplane Tickets",
                        {"passenger": passenger, "flight": f.name, "docstatus": ["!=", 2]}):
        frappe.throw("You have already booked this flight.")

    chosen = set(frappe.parse_json(add_ons or "[]"))
    if not chosen.issubset(ADD_ON_PRICES):
        frappe.throw("Invalid add-on selected.")

    ticket = frappe.get_doc({
        "doctype": "Airplane Tickets",
        "passenger": passenger,
        "flight": f.name,
        "source_airport": f.source_airport,
        "destination_airport": f.destination_airport,
        "source_airport_code": f.source_airport_code,
        "destination_airport_code": f.destination_airport_code,
        "departure_date": f.date_of_departure,
        "departure_time": f.time_of_departure,
        "duration_of_flight": f.duration,
        "flight_price": f.flight_price,
        "gate_number": f.get("gate_number"),
        "status": "Booked",
        "seat": seat,
        "add_on": [{"item": a, "amount": ADD_ON_PRICES[a]} for a in chosen],
    }).insert(ignore_permissions=True)

    return {
        "ticket": ticket.name,
        "seat": ticket.seat,
        "total": ticket.total_amount,
    }


@frappe.whitelist(allow_guest=True, methods=["POST"])
def get_my_bookings(token: str):
    passenger = get_passenger(token)
    if not passenger:
        return {}

    tickets = frappe.get_all(
        "Airplane Tickets",
        filters={"passenger": passenger, "docstatus": ["!=", 2]},
        fields=["flight", "seat"],
    )
    return {t.flight: t.seat for t in tickets}


@frappe.whitelist(allow_guest=True)
def get_flight_details(flight: str):
    f = get_flight(flight)
    return {
        "source_airport": f.source_airport,
        "destination_airport": f.destination_airport,
        "source_airport_code": f.source_airport_code,
        "destination_airport_code": f.destination_airport_code,
        "departure_date": str(f.date_of_departure),
        "departure_time": str(f.time_of_departure),
        "duration_of_flight": f.duration,
        "flight_price": f.flight_price,
        "gate_number": f.get("gate_number"),
    }