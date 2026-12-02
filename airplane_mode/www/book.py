import frappe
from frappe.utils import format_duration, today

from airplane_mode.api import has_departed


def get_context(context):
    context.no_cache = 1

    flights = frappe.get_all(
        "Airplane Flight",
        filters={
            "is_published": 1,
            "status": "Scheduled",
            "date_of_departure": [">=", today()],
        },
        fields=[
            "name", "source_airport", "source_airport_code",
            "destination_airport", "destination_airport_code",
            "date_of_departure", "time_of_departure", "duration", "flight_price",
        ],
        order_by="date_of_departure asc, time_of_departure asc",
    )

    context.flights = [
        f for f in flights
        if not has_departed(f.date_of_departure, f.time_of_departure)
    ]
    for f in context.flights:
        f.duration_text = format_duration(f.duration or 0)