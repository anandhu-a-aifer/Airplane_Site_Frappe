frappe.ready(function () {
    $("head").append('<link rel="stylesheet" href="/assets/airplane_mode/css/shop.css">');
    $("body").addClass("am-lead");

    const params = new URLSearchParams(window.location.search);
    const shop = params.get("airport_shop");
    if (!shop) return;

    let attempts = 0;
    const timer = setInterval(() => {
        attempts++;
        const field = frappe.web_form?.fields_dict?.shop;

        if (field) {
            clearInterval(timer);
            field.df.ignore_validation = 1;
            frappe.web_form.set_value("shop", shop);

            const shopName = params.get("shop_name");
            if (shopName) {
                $("<p class='text-muted'></p>")
                    .text("Enquiring about: " + shopName)
                    .appendTo(field.$wrapper);
            }
        } else if (attempts >= 50) {
            clearInterval(timer);
        }
    }, 100);
});