from pages import get_page, page_count

def test_partial_last_page():
    assert page_count(25, 10) == 3

def test_single_short_page():
    assert page_count(3, 10) == 1

def test_exact_pages():
    assert page_count(20, 10) == 2

def test_no_items():
    assert page_count(0, 10) == 0

def test_get_page():
    assert get_page([1, 2, 3, 4, 5], 2, 2) == [3, 4]
