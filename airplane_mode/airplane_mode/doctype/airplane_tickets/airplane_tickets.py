# Copyright (c) 2026, Anandhu A and contributors
# For license information, please see license.txt

import random
import re

import frappe
from frappe.model.document import Document


class AirplaneTickets(Document):

    def before_insert(self):
        # Keep the chosen seat; assign a random one only if left blank
        capacity = self.get_capacity()
        taken = self.get_taken_seats()

        if len(taken) >= capacity:
            frappe.throw("No valid seat: this flight is full.")

        if not self.seat:
            free = [n for n in range(1, capacity + 1) if n not in taken]
            if not free:
                frappe.throw("No valid seat: this flight is full.")
            self.seat = str(random.choice(free))

    def validate(self):
        if self.has_value_changed("seat") or self.has_value_changed("flight"):
            self.validate_seat()
        self.remove_duplicate_addons()

    def get_capacity(self):
        # The lock stops two bookings getting the same seat at once
        airplane = frappe.db.get_value(
            "Airplane Flight", self.flight, "airplane", for_update=True
        )
        if not airplane:
            frappe.throw("No airplane assigned to this flight.")

        capacity = frappe.db.get_value("Airplane", airplane, "capacity")
        if not capacity or int(capacity) < 1:
            frappe.throw("Airplane capacity is not configured.")

        return int(capacity)

    def get_taken_seats(self):
        seats = frappe.get_all(
            "Airplane Tickets",
            filters={
                "flight": self.flight,
                "name": ["!=", self.name or ""],
                "docstatus": ["!=", 2],
            },
            pluck="seat",
        )
        # One entry per ticket; older seats like "35A" count as 35
        numbers = []
        for seat in seats:
            match = re.match(r"\d+", str(seat or ""))
            numbers.append(int(match.group()) if match else None)
        return numbers

    def validate_seat(self):
        capacity = self.get_capacity()
        seat = str(self.seat or "").strip()

        if not (seat.isdecimal() and 1 <= int(seat) <= capacity):
            frappe.throw(f"No valid seat. Choose from 1 to {capacity}.")

        if int(seat) in self.get_taken_seats():
            frappe.throw("No valid seat: that seat is already booked.")

        self.seat = str(int(seat))

    def remove_duplicate_addons(self):
        seen_items = set()
        unique_add_ons = []

        for addon in self.add_on:
            if addon.item not in seen_items:
                seen_items.add(addon.item)
                unique_add_ons.append(addon)

        self.set("add_on", unique_add_ons)

    def before_save(self):
        add_on_total = sum((addon.amount or 0) for addon in self.add_on)
        self.total_amount = (self.flight_price or 0) + add_on_total

    def on_submit(self):
        flight = frappe.get_doc("Airplane Flight", self.flight)
        flight.status = "Completed"
        flight.save()

    # begin: auto-generated types
    # This code is auto-generated. Do not modify anything in this block.

    from typing import TYPE_CHECKING

    if TYPE_CHECKING:
        from airplane_mode.airplane_mode.doctype.airplane_ticket_add_on_item.airplane_ticket_add_on_item import AirplaneTicketAddonItem
        from frappe.types import DF

        add_on: DF.Table[AirplaneTicketAddonItem]
        amended_from: DF.Link | None
        departure_date: DF.Data
        departure_time: DF.Time
        destination_airport: DF.Link | None
        destination_airport_code: DF.Data
        duration_of_flight: DF.Duration
        flight: DF.Link
        flight_price: DF.Currency
        gate_number: DF.Data | None
        passenger: DF.Link
        seat: DF.Data | None
        source_airport: DF.Link | None
        source_airport_code: DF.Data
        status: DF.Literal["Booked", "Checked-In", "Boarded"]
        total_amount: DF.Currency
    # end: auto-generated types

    _DOCTYPE_NAME = "Airplane Tickets"