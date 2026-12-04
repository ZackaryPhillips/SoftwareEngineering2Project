from search import find

def test_first_numbers():
    assert find([1, 3, 5, 7], 3) == 1
    assert find([1, 3, 5, 7], 1) == 0

def test_last_number():
    assert find([1, 3, 5, 7], 7) == 3

def test_missing_number():
    assert find([1, 3, 5, 7], 6) == -1
