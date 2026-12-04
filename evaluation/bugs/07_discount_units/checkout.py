from discounts import get_discount


def subtotal(cart):
    return sum(item["price"] * item["quantity"] for item in cart)


def total(cart, code=None):
    """Price of the cart after any discount."""
    price = subtotal(cart)
    return round(price - price * get_discount(code), 2)
