// Copyright (c) 2026, Anandhu A and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Airline", {
// 	refresh(frm) {

// 	},
// });



frappe.ui.form.on("Airline", {
    refresh(frm) {
        // Check whether the Website field has a value
        if (frm.doc.website) {

            // Add a clickable website link
            frm.add_web_link(frm.doc.website, "Visit Airline Website");
        }
    }
});

