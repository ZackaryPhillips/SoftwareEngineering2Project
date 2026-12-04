from users import remove_inactive

def names(*users):
    return [u["name"] for u in remove_inactive([{"name": n, "active": a} for n, a in users])]

def test_neighbouring_inactive_users():
    assert names(("a", True), ("b", False), ("c", False), ("d", True)) == ["a", "d"]

def test_all_inactive():
    assert names(("a", False), ("b", False), ("c", False)) == []

def test_one_inactive():
    assert names(("a", True), ("b", False), ("c", True)) == ["a", "c"]

def test_none_inactive():
    assert names(("a", True)) == ["a"]
