CATEGORY_RULES: list[tuple[tuple[str, ...], str]] = [
    (("payroll", "salary", "gusto", "adp", "benefits"), "PAYROLL"),
    (("aws", "cloud", "gcp", "azure", "github", "figma", "saas", "software"), "SOFTWARE_CLOUD"),
    (("rent", "lease", "wework", "utility", "electric", "office"), "FACILITIES"),
    (("ads", "google ads", "meta", "marketing", "campaign"), "MARKETING"),
    (("tax", "irs", "vat", "gst"), "TAXES"),
    (("stripe", "retainer", "client", "invoice", "subscription"), "CUSTOMER_REVENUE"),
    (("supplier", "inventory", "freight", "shipping"), "SUPPLIERS"),
]


def categorize_text(description: str, amount: float) -> str:
    lower = description.lower()
    for keywords, category in CATEGORY_RULES:
        if any(k in lower for k in keywords):
            return category
    return "CUSTOMER_REVENUE" if amount > 0 else "OPERATING_OTHER"
