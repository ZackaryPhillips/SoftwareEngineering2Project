import csv
import io


def load_sales(text):
    """Read "product,units" lines into a list of rows."""
    return list(csv.DictReader(io.StringIO(text)))


def best_seller(text):
    """Return the name of the product that sold the most units."""
    rows = load_sales(text)
    return max(rows, key=lambda row: row["units"])["product"]
