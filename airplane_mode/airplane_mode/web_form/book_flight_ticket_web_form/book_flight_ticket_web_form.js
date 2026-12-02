frappe.ready(function () {
    function fill(flight) {
        if (!flight) return;

        frappe.call({
            method: "airplane_mode.api.get_flight_details",
            args: { flight },
            callback: (r) => {
                Object.entries(r.message || {}).forEach(([fieldname, value]) => {
                    const field = frappe.web_form.fields_dict[fieldname];
                    if (field) {
                        field.df.ignore_validation = 1;
                        frappe.web_form.set_value(fieldname, value);
                    }
                });
            },
        });
    }

    let attempts = 0;
    const timer = setInterval(() => {
        attempts++;

        if (frappe.web_form?.fields_dict?.flight) {
            clearInterval(timer);
            frappe.web_form.on("flight", (field, value) => fill(value));

            const data = JSON.parse(localStorage.getItem("selected_flight_data") || "{}");
            if (data.flight) {
                frappe.web_form.set_value("flight", data.flight);
                fill(data.flight);
                localStorage.removeItem("selected_flight_data");
            }
        } else if (attempts >= 50) {
            clearInterval(timer);
        }
    }, 100);
});