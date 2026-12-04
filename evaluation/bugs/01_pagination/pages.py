def page_count(total_items, page_size):
    """How many pages are needed to show every item."""
    return total_items // page_size


def get_page(items, page, page_size):
    """Return the items on a page. The first page is 1."""
    start = (page - 1) * page_size
    return items[start:start + page_size]
