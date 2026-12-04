DISCOUNTS = {"SAVE10": 10, "HALF": 50}


def get_discount(code):
    """Return the discount for a code as a percentage, such as 10 for 10% off."""
    return DISCOUNTS.get(code, 0)
