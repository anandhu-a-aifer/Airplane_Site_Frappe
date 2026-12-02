import frappe


def get_context(context):
    context.no_cache = 1

    shop_name = frappe.form_dict.get("shop")

    if not shop_name:
        frappe.throw("Please select a shop.")

    if not frappe.db.exists("Airport Shop", shop_name):
        frappe.throw("Shop not found.")

    shop = frappe.get_doc("Airport Shop", shop_name)

    if shop.status != "Available":
        frappe.throw("This shop is currently unavailable.")

    context.shop = shop