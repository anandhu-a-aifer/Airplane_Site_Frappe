
# Copyright (c) 2026, Anandhu A and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.website.website_generator import WebsiteGenerator
from typing import TYPE_CHECKING


class AirplaneFlight(WebsiteGenerator):

    website = frappe._dict(
        template="templates/generators/airplane_flight.html",
        condition_field="is_published",
        page_title_field="name"
    )

    # begin: auto-generated types
    # This code is auto-generated. Do not modify anything in this block.

    from typing import TYPE_CHECKING

    if TYPE_CHECKING:
        from airplane_mode.airplane_mode.doctype.airplane_flight_crew.airplane_flight_crew import AirplaneFlightCrew
        from frappe.types import DF

        airplane: DF.Link
        amended_from: DF.Link | None
        crew_members: DF.Table[AirplaneFlightCrew]
        date_of_departure: DF.Date
        destination_airport: DF.Link
        destination_airport_code: DF.Data | None
        duration: DF.Duration
        flight_price: DF.Currency
        gate_number: DF.Data
        is_published: DF.Check
        route: DF.Data | None
        source_airport: DF.Link
        source_airport_code: DF.Data | None
        status: DF.Literal["Scheduled", "Completed", "Cancelled"]
        time_of_departure: DF.Time
    # end: auto-generated types

    _DOCTYPE_NAME = "Airplane Flight"

    def validate(self):
        self.validate_duplicate_crew_members()

    def validate_duplicate_crew_members(self):
        assigned_members = set()

        for row in self.crew_members or []:

            if not row.crew_member:
                continue

            if row.crew_member in assigned_members:
                frappe.throw(
                    _("Crew member {0} is assigned more than once.")
                    .format(row.crew_member)
                )

            assigned_members.add(row.crew_member)

    def on_update(self):
        if self.has_value_changed("gate_number"):
            frappe.enqueue(
            "airplane_mode.tasks.update_ticket_gate_numbers",
            queue="short",
            flight_name=self.name,
            gate_number=self.gate_number,
            enqueue_after_commit=True
        )
