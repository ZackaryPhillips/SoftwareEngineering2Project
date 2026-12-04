from shopping import ShoppingList

def test_lists_are_separate():
    first, second = ShoppingList("Ann"), ShoppingList("Bob")
    first.add("milk")
    assert second.items == []

def test_starting_items():
    shopping = ShoppingList("Ann", ["eggs"])
    shopping.add("milk")
    assert shopping.items == ["eggs", "milk"]
    assert shopping.count() == 2
