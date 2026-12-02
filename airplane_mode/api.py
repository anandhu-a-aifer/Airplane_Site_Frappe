import hashlib
import hmac
import re

import frappe
from frappe.rate_limiter import rate_limit
from frappe.utils import get_datetime, now_datetime
from frappe.utils.password import get_encryption_key

# Names must exactly match your Airplane Ticket Addon Type records
ADD_ON_PRICES = {
    "Extra Baggage": 1500,
    "In-Flight Meal": 500,
}
MAX_PER_BOOKING = 6


def has_departed(date, time):
    return get_datetime(f"{date} {time}") <= now_datetime()


def get_flight(name, for_update=False):
    f = frappe.get_doc("Airplane Flight", name, for_update=for_update)
    if (not f.is_published or f.status != "Scheduled"
            or has_departed(f.date_of_departure, f.time_of_departure)):
        frappe.throw("This flight is not available.")
    return f


def make_token(passenger):
    # Signed, so visitors can't use someone else's passenger ID
    signature = hmac.new(
        get_encryption_key().encode(),
        f"flight-passenger:{passenger}".encode(),
        hashlib.sha256,
    ).hexdigest()
    return f"{passenger}.{signature}"


def read_token(token):
    passenger = str(token).rsplit(".", 1)[0]
    if hmac.compare_digest(make_token(passenger).encode(), str(token).encode()):
        return passenger
    return None


def get_tickets(tokens):
    passengers = {read_token(t): t for t in frappe.parse_json(tokens or "[]")[:20]}
    passengers.pop(None, None)
    if not passengers:
        return []

    tickets = frappe.get_all(
        "Airplane Tickets",
        filters={"passenger": ["in", list(passengers)], "docstatus": ["!=", 2]},
        fields=["flight", "passenger", "seat"],
    )
    for t in tickets:
        t.token = passengers.get(str(t.passenger))
    return tickets


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60 * 60)
def save_passenger(first_name: str, date_of_birth: str, last_name: str | None = None):
    passenger = frappe.get_doc({
        "doctype": "Flight Passenger",
        "first_name": first_name,
        "last_name": last_name,
        "date_of_birth": date_of_birth,
    }).insert(ignore_permissions=True)

    return {
        "token": make_token(passenger.name),
        "name": passenger.get("full_name") or first_name,
    }


@frappe.whitelist(allow_guest=True, methods=["POST"])
def get_booking_options(flight: str, tokens: str | list | None = None):
    f = get_flight(flight)
    seats = frappe.get_all(
        "Airplane Tickets",
        filters={"flight": f.name, "docstatus": ["!=", 2]},
        pluck="seat",
    )
    taken = [int(m.group()) for s in seats if (m := re.match(r"\d+", str(s or "")))]

    return {
        "price": f.flight_price,
        "capacity": int(frappe.db.get_value("Airplane", f.airplane, "capacity") or 0),
        "taken": taken,
        "booked": [t.token for t in get_tickets(tokens) if t.flight == f.name],
        "add_ons": ADD_ON_PRICES,
    }


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=60 * 60)
def book_tickets(flight: str, bookings: str | list, add_ons: str | list | None = None):
    bookings = frappe.parse_json(bookings)
    if not bookings or len(bookings) > MAX_PER_BOOKING:
        frappe.throw(f"Choose between 1 and {MAX_PER_BOOKING} passengers.")

    chosen = set(frappe.parse_json(add_ons or "[]"))
    if not chosen.issubset(ADD_ON_PRICES):
        frappe.throw("Invalid add-on selected.")

    f = get_flight(flight, for_update=True)
    tickets = []

    # If any ticket fails, the whole booking is rolled back
    for booking in bookings:
        passenger = read_token(booking["token"])
        if not passenger:
            frappe.throw("A saved passenger is invalid. Remove and add them again.")

        if frappe.db.exists("Airplane Tickets",
                            {"passenger": passenger, "flight": f.name, "docstatus": ["!=", 2]}):
            frappe.throw("One of these passengers is already booked on this flight.")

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
            "seat": booking["seat"],
            "add_on": [{"item": a, "amount": ADD_ON_PRICES[a]} for a in chosen],
        }).insert(ignore_permissions=True)
        tickets.append(ticket)

    return {
        "tickets": [{"name": t.name, "seat": t.seat} for t in tickets],
        "total": sum(t.total_amount for t in tickets),
    }


@frappe.whitelist(allow_guest=True, methods=["POST"])
def get_my_bookings(tokens: str | list):
    result = {}
    for t in get_tickets(tokens):
        result.setdefault(t.flight, {})[t.token] = t.seat
    return result


# Used by the booking Web Form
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