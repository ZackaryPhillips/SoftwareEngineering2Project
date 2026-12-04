class ShoppingList:
    def __init__(self, owner, items=[]):
        self.owner = owner
        self.items = items

    def add(self, item):
        self.items.append(item)

    def count(self):
        return len(self.items)
