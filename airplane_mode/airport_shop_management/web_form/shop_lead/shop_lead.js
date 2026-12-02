frappe.ready(function () {
    const shop = new URLSearchParams(window.location.search).get("airport_shop");
    if (!shop) return;

    let attempts = 0;
    const timer = setInterval(() => {
        attempts++;
        const field = frappe.web_form?.fields_dict?.shop;

        if (field) {
            clearInterval(timer);
            field.df.ignore_validation = 1;
            frappe.web_form.set_value("shop", shop);
        } else if (attempts >= 50) {
            clearInterval(timer);
        }
    }, 100);
});