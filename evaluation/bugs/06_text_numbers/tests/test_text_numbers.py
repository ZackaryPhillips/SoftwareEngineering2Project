from sales import best_seller

def test_different_lengths():
    assert best_seller("product,units\npens,9\nbooks,120\n") == "books"

def test_same_length():
    assert best_seller("product,units\npens,30\nbooks,20\n") == "pens"
