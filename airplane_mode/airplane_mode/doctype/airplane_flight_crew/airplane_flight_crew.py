# Copyright (c) 2026, Anandhu A and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document


class AirplaneFlightCrew(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		crew_member: DF.Link | None
		designation: DF.Literal["Pilot", "Co-Pilot", "Cabin Crew"]
		parent: DF.Data
		parentfield: DF.Data
		parenttype: DF.Data
	# end: auto-generated types

	_DOCTYPE_NAME = "Airplane Flight Crew"
