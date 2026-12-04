# Evaluation results: ollama

Run on 2026-12-04. **7 of 10 bugs fixed**, as shown by tests the AI did not see.

| Bug | Result | Tests | AI's confidence | Time |
|---|---|---|---|---|
| 01_pagination | Fixed | 2 fixed, 3 still passing | high | 12 s |
| 02_shared_list | Fixed | 1 fixed, 1 still passing | high | 12 s |
| 03_skipped_users | Fixed | 2 fixed, 2 still passing | high | 16 s |
| 04_search_hangs | Fixed | 2 fixed, 1 still passing | high | 16 s |
| 05_empty_grades | Fixed | 1 fixed, 2 still passing | high | 20 s |
| 06_text_numbers | Could not be tested | The code to replace wasn't found in the attached files (sales.py). | high | 16 s |
| 07_discount_units | Fixed | 1 fixed, 2 still passing | high | 16 s |
| 08_grid_rows | Could not be tested | The code to replace wasn't found in the attached files (board.py). | high | 16 s |
| 09_cache_order | Could not be tested | The code to replace wasn't found in the attached files (cache.py). | high | 28 s |
| 10_meeting_times | Fixed | 1 fixed, 2 still passing | high | 16 s |

## What the AI said

### 01_pagination

**Report:** With 25 products and 10 per page, the site only shows 2 pages, so the last 5 products can't be reached.

````
Summary: The page counting function uses integer division which truncates the result, failing to account for partial final pages.
Confidence: high

Explanation:
The `page_count` function uses standard integer division (`//`). When the total number of items is not perfectly divisible by the page size (e.g., 25 items / 10 items per page = 2.5), integer division rounds down (2), causing the last partial page (containing the remaining 5 items) to be missed in the pagination logic.

Suspected locations:
  - pages.py: The function `page_count` is responsible for determining the total number of pages needed, and its implementation uses incorrect integer division for ceiling calculation.

Proposed fix for pages.py:
--- original
return total_items // page_size
+++ replacement
return (total_items + page_size - 1) // page_size
````

### 02_shared_list

**Report:** When one user adds something to their shopping list, it also shows up in other users' lists.

````
Summary: Shopping lists share the same internal item list because a mutable default argument is used in the class constructor.
Confidence: high

Explanation:
In Python, default arguments like `items=[]` are evaluated only once when the function (or method) is defined. Since a list is a mutable object, every time `ShoppingList` is instantiated without explicitly providing an `items` list, all instances end up pointing to the exact same list object in memory. Therefore, adding an item to one list affects all lists that use the default argument.

Suspected locations:
  - shopping.py: The mutable default argument `items=[]` causes all instances without a specified list to share the same list object.

Proposed fix for shopping.py:
--- original
    def __init__(self, owner, items=[]):
        self.owner = owner
        self.items = items
+++ replacement
    def __init__(self, owner, items=None):
        self.owner = owner
        self.items = items if items is not None else []
````

### 03_skipped_users

**Report:** remove_inactive() leaves some inactive users behind. It seems to happen when two of them are next to each other.

````
Summary: Removing elements from a list while iterating over it causes subsequent elements to be skipped.
Confidence: high

Explanation:
The loop iterates over the `users` list. When `users.remove(user)` is executed, the list shifts its elements. This change in list structure confuses the iterator, causing it to skip the element that immediately follows the removed item, especially if that subsequent item is also inactive.

Suspected locations:
  - users.py: The loop structure (lines 3-6) modifies the list (`users.remove(user)`) while simultaneously iterating over it (`for user in users:`), which is unsafe and leads to skipped elements.

Proposed fix for users.py:
--- original
    for user in users:
        if not user["active"]:
            users.remove(user)
    return users
+++ replacement
    return [user for user in users if user["active"]]
````

### 04_search_hangs

**Report:** The program freezes when I search for some numbers. find([1, 3, 5, 7], 7) never returns, but searching for 3 works.

````
Summary: The binary search implementation contains an off-by-one error in updating the lower bound, causing an infinite loop when the target is greater than the middle element.
Confidence: high

Explanation:
When `numbers[middle] < target`, the target must lie in the right half of the remaining array. By setting `low = middle` (Line 10), the algorithm includes `middle` in the next search iteration. If the target is the largest element and the search space is small, `middle` can remain the same, leading to the search space failing to shrink and the loop freezing (infinite loop). The lower bound must be set to `middle + 1` to ensure the search space contracts correctly.

Suspected locations:
  - search.py: Line 10 updates the 'low' pointer when the middle element is too small, but fails to advance past the current middle index, causing an infinite loop.

Proposed fix for search.py:
--- original
            low = middle
+++ replacement
            low = middle + 1
````

### 05_empty_grades

**Report:** The class report crashes when a new student has no scores yet.

````
Summary: The class report crashes with a ZeroDivisionError when a student has an empty list of scores.
Confidence: high

Explanation:
The function `average(scores)` divides the sum of scores by the number of scores (`len(scores)`). If a student has no scores, the list is empty, and `len(scores)` is zero, causing the division by zero error. Furthermore, the class_report logic does not handle the case where the score list is empty, violating its own documentation which states it should map to None in this scenario.

Suspected locations:
  - grades.py in average(), line 2: The ZeroDivisionError occurs here when the input list 'scores' is empty.
  - grades.py in class_report(), line 9: This line calls the vulnerable `average` function without checking if the score list is empty, which leads to the crash.

Proposed fix for grades.py:
--- original
    for name, scores in students.items():
        report[name] = round(average(scores), 1)
+++ replacement
    for name, scores in students.items():
        if scores:
            report[name] = round(average(scores), 1)
        else:
            report[name] = None
````

### 06_text_numbers

**Report:** best_seller() picks the wrong product. Pens sold 9 units and books sold 120, but it says pens are the best seller.

````
Summary: The units field is treated as a string instead of an integer, causing incorrect sorting based on lexicographical comparison.
Confidence: high

Explanation:
When `csv.DictReader` parses the data, the values in the 'units' column are read as strings. When `max()` compares these strings (e.g., comparing '9' and '120'), it uses lexicographical order. In string comparison, '9' is considered greater than '120' because '9' comes after '1' in the ASCII table, resulting in the function picking the product with 9 units.

Suspected locations:
  - sales.py: Line 13 performs the maximum comparison using `row["units"]` as the key. If 'units' contains string representations of numbers, this comparison will be lexicographical.

Proposed fix for sales.py:
--- original
return max(rows, key=lambda row: row["units"])"product"]
+++ replacement
return max(rows, key=lambda row: int(row["units"]))["product"]
````

### 07_discount_units

**Report:** Using the code SAVE10 on a $50 cart gives a total of -450 instead of 45.

````
Summary: The discount percentage is being used as a direct multiplier instead of a percentage factor (dividing by 100).
Confidence: high

Explanation:
The `get_discount` function returns the discount rate as a whole number percentage (e.g., 10 for 10%). However, the `total` function calculates the discount amount using `price * get_discount(code)`, treating 10 as 10 times the price, leading to an excessively large subtraction (50 * 10 = 500). To correctly apply a percentage discount, the returned percentage must be divided by 100 before multiplication.

Suspected locations:
  - checkout.py: The calculation of the discounted total occurs here, and the discount value is not being properly converted from a percentage integer to a factor.

Proposed fix for checkout.py:
--- original
return round(price - price * get_discount(code), 2)
+++ replacement
return round(price - price * (get_discount(code) / 100), 2)
````

### 08_grid_rows

**Report:** Placing one piece on the board fills the whole column instead of a single square.

````
Summary: The board is initialized incorrectly, causing all rows to reference the same mutable list object.
Confidence: high

Explanation:
In Python, using list multiplication (`*`) like `[[

Suspected locations:
  - board.py: The list multiplication used in `new_board` creates multiple references to the exact same inner list object, not independent rows. Consequently, modifying a cell in one row (e.g., board[y][x]) affects that cell in all other rows.

Proposed fix for board.py:
--- original
    return [["] * width] * height
+++ replacement
    return [["] * width for _ in range(height)]
````

### 09_cache_order

**Report:** The cache throws away values that I only just used. They should be kept, and the ones I haven't used for longest should go first.

````
Summary: The cache does not track usage order, failing to implement Least Recently Used (LRU) eviction.
Confidence: high

Explanation:
The current implementation uses a standard Python dictionary, which tracks insertion order but does not update item position when an item is accessed via `get`. When the cache reaches its size limit, the eviction logic relies on `next(iter(self.values))`, which only retrieves the item inserted first, regardless of whether it has been recently accessed. For LRU behavior, the data structure must maintain and update the order of usage.

Suspected locations:
  - cache.py, line 6: The use of a standard dictionary (self.values = {}) prevents proper tracking of usage frequency/recency, which is required for LRU caching.
  - cache.py, line 8: The `get` method lacks logic to promote an accessed item to the 'most recently used' position.
  - cache.py, line 13: The eviction logic in `put` relies on iteration order, which is not dynamically updated by `get`.

Proposed fix for cache.py:
--- original
import collections

class RecentCache:
+++ replacement
from collections import OrderedDict

class RecentCache:

Proposed fix for cache.py:
--- original
    def get(self, key):
        return self.values.get(key)
+++ replacement
    def get(self, key):
        value = self.values.get(key)
        if value is not None:
            self.values.move_to_end(key)
        return value

Proposed fix for cache.py:
--- original
    def put(self, key, value):
        if key not in self.values and len(self.values) >= self.size:
            oldest = next(iter(self.values))
            del self.values[oldest]
        self.values[key] = value
+++ replacement
    def put(self, key, value):
        if key in self.values:
            self.values.move_to_end(key)
            self.values[key] = value
        else:
            if len(self.values) >= self.size:
                self.values.popitem(last=False) # Remove LRU item
            self.values[key] = value
````

### 10_meeting_times

**Report:** I have an all-day workshop from 9 to 17 and a short call from 10 to 11, but hours_busy() says I'm only busy for 2 hours.

````
Summary: The interval merging logic incorrectly truncates larger busy periods during overlaps.
Confidence: high

Explanation:
When two meetings overlap (e.g., (9, 17) and (10, 11)), the code updates the end of the existing block using the current meeting's end time (`end`) without checking if the existing block's end time is later. This results in the combined block having the end time of the shorter meeting, causing the total busy time calculation to be too low.

Suspected locations:
  - meetings.py: The merge operation in busy_times fails to ensure the resulting interval encompasses the full span of both overlapping meetings.

Proposed fix for meetings.py:
--- original
            blocks[-1] = (blocks[-1][0], end)
+++ replacement
            blocks[-1] = (blocks[-1][0], max(blocks[-1][1], end))
````
