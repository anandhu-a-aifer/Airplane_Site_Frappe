
import frappe


def get_context(context):
    context.no_cache = 1

    context.shops = frappe.get_all(
        "Airport Shop",
        filters={"status": "Available"},
        fields=[
            "name",
            "shop_name",
            "airport",
            "area",
            "floor",
            "status"
        ],
        order_by="shop_name asc"
    )
