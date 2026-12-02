
import frappe
from frappe import _


def execute(filters=None):
    columns = get_columns()
    data = get_data()

    total_revenue = sum(row["revenue"] for row in data)

    # Create total row
    data.append({
        "airline": _("Total"),
        "revenue": total_revenue
    })

    # Donut chart
    chart = {
        "data": {
            "labels": [row["airline"] for row in data[:-1]],
            "datasets": [
                {
                    "name": _("Revenue"),
                    "values": [row["revenue"] for row in data[:-1]]
                }
            ]
        },
        "type": "donut",
        "height": 300
    }

    # Report summary
    report_summary = [
        {
            "value": total_revenue,
            "label": _("Total Revenue"),
            "datatype": "Currency",
            "indicator": "Green"
        }
    ]

    return columns, data, None, chart, report_summary


def get_columns():
    return [
        {
            "fieldname": "airline",
            "label": _("Airline"),
            "fieldtype": "Link",
            "options": "Airline",
            "width": 250
        },
        {
            "fieldname": "revenue",
            "label": _("Revenue"),
            "fieldtype": "Currency",
            "width": 200
        }
    ]


def get_data():
    # Get all airlines, including airlines with zero revenue
    airlines = frappe.get_all(
        "Airline",
        fields=["name"]
    )

    # Get all airplanes
    airplanes = frappe.get_all(
        "Airplane",
        fields=["name", "airline"]
    )

    # Map airplane to airline
    airplane_airline = {
        airplane.name: airplane.airline
        for airplane in airplanes
    }

    # Get all flights
    flights = frappe.get_all(
        "Airplane Flight",
        fields=["name", "airplane"]
    )

    # Map flight to airline
    flight_airline = {
        flight.name: airplane_airline.get(flight.airplane)
        for flight in flights
    }

    # Initialize revenue for every airline
    revenue_by_airline = {
        airline.name: 0
        for airline in airlines
    }

    # Get only submitted tickets
    tickets = frappe.get_all(
        "Airplane Tickets",
        filters={
            "docstatus": 1
        },
        fields=["flight", "total_amount"]
    )

    # Calculate revenue for each airline
    for ticket in tickets:
        airline = flight_airline.get(ticket.flight)

        if airline in revenue_by_airline:
            revenue_by_airline[airline] += ticket.total_amount or 0

    # Prepare report data
    data = [
        {
            "airline": airline,
            "revenue": revenue
        }
        for airline, revenue in revenue_by_airline.items()
    ]

    # Sort by revenue (highest first)
    data.sort(
        key=lambda row: row["revenue"],
        reverse=True
    )

    return data
