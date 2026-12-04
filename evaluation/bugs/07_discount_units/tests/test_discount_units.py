from checkout import total
from discounts import get_discount

CART = [{"price": 20, "quantity": 2}, {"price": 10, "quantity": 1}]

def test_discount():
    assert total(CART, "SAVE10") == 45
    assert total(CART, "HALF") == 25

def test_no_discount():
    assert total(CART) == 50

def test_discount_is_a_percentage():
    assert get_discount("SAVE10") == 10
