// Copyright (c) 2026, Anandhu A and contributors
// For license information, please see license.txt


frappe.ui.form.on("Airplane Tickets", {
    refresh(frm) {
        frm.add_custom_button("Set Seat", () => {
            frappe.prompt(
                [
                    {
                        label: "Seat Number",
                        fieldname: "seat",
                        fieldtype: "Data",
                        reqd: 1
                    }
                ],
                (values) => {
                    frm.set_value("seat", values.seat);
                },
                "Enter Seat Number",
                "Set Seat"
            );
        });
    }
});

