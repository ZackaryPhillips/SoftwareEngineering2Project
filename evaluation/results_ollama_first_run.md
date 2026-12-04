# Evaluation results: ollama

Run on 2026-12-04. **5 of 10 bugs fixed**, as shown by tests the AI did not see.

| Bug | Result | Tests | AI's confidence | Time |
|---|---|---|---|---|
| 01_pagination | Fixed | 2 fixed, 3 still passing | high | 20 s |
| 02_shared_list | Could not be tested | The code to replace wasn't found in the attached files (shopping.py). | high | 12 s |
| 03_skipped_users | Could not be tested | The code to replace wasn't found in the attached files (users.py). | high | 16 s |
| 04_search_hangs | Could not be tested | The code to replace wasn't found in the attached files (search.py). | high | 16 s |
| 05_empty_grades | Fixed | 1 fixed, 2 still passing | high | 16 s |
| 06_text_numbers | Fixed | 1 fixed, 1 still passing | high | 16 s |
| 07_discount_units | Fixed | 1 fixed, 2 still passing | high | 16 s |
| 08_grid_rows | Could not be tested | The code to replace wasn't found in the attached files (board.py). | high | 12 s |
| 09_cache_order | Could not be tested | The code to replace wasn't found in the attached files (cache.py). | high | 24 s |
| 10_meeting_times | Fixed | 1 fixed, 2 still passing | high | 20 s |

## What the AI said

### 01_pagination

**Report:** With 25 products and 10 per page, the site only shows 2 pages, so the last 5 products can't be reached.

````
Summary: The page count function incorrectly calculates the total number of required pages because it uses floor division.
Confidence: high

Explanation:
The `page_count` function uses standard integer division (`//`). When the total number of items (25) is not evenly divisible by the page size (10), floor division truncates the result (25 // 10 = 2). This calculation ignores the partial final page containing the remaining items, resulting in an insufficient page count.

Suspected locations:
  - pages.py: The function is responsible for determining the total number of available pages, and its use of integer division is the root cause of the bug.

Proposed fix for pages.py:
--- original
    return total_items // page_size
+++ replacement
    return (total_items + page_size - 1) // page_size
````

### 02_shared_list

**Report:** When one user adds something to their shopping list, it also shows up in other users' lists.

````
Summary: Mutable default argument used for initializing the items list causes all ShoppingList instances to share the same list object.
Confidence: high

Explanation:
In Python, default arguments are evaluated only once when the function is defined. Using a mutable type (like a list, `[]`) as a default argument means that all instances of ShoppingList that are created without providing a custom `items` list will refer to the exact same list object. When one instance modifies this shared list (e.g., by calling `add`), all other instances are affected.

Suspected locations:
  - shopping.py: The mutable default argument `items=[]` in the constructor is the root cause of the shared state issue.

Proposed fix for shopping.py:
--- original
2 |     def __init__(self, owner, items=[]):
3 |         self.owner = owner
4 |         self.items = items
+++ replacement
2 |     def __init__(self, owner, items=None):
3 |         self.owner = owner
4 |         self.items = items if items is not None else []
````

### 03_skipped_users

**Report:** remove_inactive() leaves some inactive users behind. It seems to happen when two of them are next to each other.

````
Summary: The function fails to remove all inactive users because it modifies the list while iterating over it.
Confidence: high

Explanation:
Modifying a list (by calling `users.remove(user)`) while iterating over it using a standard Python `for` loop changes the indices of subsequent elements. When an item is removed, the iterator skips over the element that shifts into the removed item's position, causing it to be overlooked if it is also inactive.

Suspected locations:
  - users.py, line 5: The line performing the removal (`users.remove(user)`) while iterating is the source of the index shifting bug.

Proposed fix for users.py:
--- original
3 |     for user in users:
4 |         if not user["active"]:
5 |             users.remove(user)
6 |     return users
+++ replacement
3 |     return [user for user in users if user["active"]]
````

### 04_search_hangs

**Report:** The program freezes when I search for some numbers. find([1, 3, 5, 7], 7) never returns, but searching for 3 works.

````
Summary: The binary search function suffers from an infinite loop because the lower bound (low) is not correctly incremented when the target is in the upper half.
Confidence: high

Explanation:
In line 10, when the target is greater than the element at the middle index (`numbers[middle] < target`), the search space should shift to the right half, starting immediately after `middle`. By setting `low = middle`, if the search range is reduced to two elements (e.g., low=2, high=3), the calculation of `middle` repeatedly lands on the current `low` index, causing the search range to not shrink and leading to an infinite loop.

Suspected locations:
  - search.py: This line incorrectly updates the lower boundary, failing to ensure the search space strictly decreases, resulting in an infinite loop.

Proposed fix for search.py:
--- original
  10 |             low = middle
+++ replacement
  10 |             low = middle + 1
````

### 05_empty_grades

**Report:** The class report crashes when a new student has no scores yet.

````
Summary: The program crashes with a ZeroDivisionError when calculating the average for a student who has no scores.
Confidence: high

Explanation:
The `average` function blindly attempts to divide the sum of scores by the number of scores (len(scores)). When a student has no scores, the `scores` list is empty, causing `len(scores)` to be zero, which triggers the ZeroDivisionError.

Suspected locations:
  - grades.py: The function 'average' performs the division but does not check for an empty input list.
  - grades.py: The function 'class_report' calls the unsafe 'average' function without verifying if the score list is empty, leading to the crash.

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
Summary: The best_seller function fails because it compares unit counts lexicographically (as strings) instead of numerically.
Confidence: high

Explanation:
The `load_sales` function uses `csv.DictReader`, which reads all cell values, including 'units', as strings. When `best_seller` uses `max()` with the key `lambda row: row["units"]`, Python performs string comparison. In string comparison, '9' is considered greater than '120', leading to the incorrect selection of the product with 9 units.

Suspected locations:
  - sales.py: The numerical comparison logic in the lambda function is faulty because the input data (units) is stored as a string.

Proposed fix for sales.py:
--- original
return max(rows, key=lambda row: row["units"])["product"]
+++ replacement
return max(rows, key=lambda row: int(row["units"]))["product"]
````

### 07_discount_units

**Report:** Using the code SAVE10 on a $50 cart gives a total of -450 instead of 45.

````
Summary: The discount code is incorrectly applied because the percentage returned by get_discount is used as a raw multiplier instead of being converted to a decimal.
Confidence: high

Explanation:
The function get_discount returns a whole number representing the percentage (e.g., 10 for 10%). In the total function, this value is multiplied directly by the price (`price * 10`), instead of being divided by 100 first (`price * (10 / 100)`). For a $50 cart, the calculation is 50 - 50 * 10 = -450, leading to the reported negative total.

Suspected locations:
  - checkout.py: The total calculation (line 11) uses the raw discount percentage value returned by get_discount without dividing it by 100.

Proposed fix for checkout.py:
--- original
return round(price - price * get_discount(code), 2)
+++ replacement
return round(price - price * (get_discount(code) / 100), 2)
````

### 08_grid_rows

**Report:** Placing one piece on the board fills the whole column instead of a single square.

````
Summary: The board initialization uses list multiplication, causing all rows to reference the same list object, so modifying one square affects the entire column/row.
Confidence: high

Explanation:
In the function new_board, the expression `[[

Suspected locations:
  - board.py: The use of list multiplication (list * integer) in Python creates multiple references to the same underlying list object. When place() modifies a cell using board[y][x], it changes that cell for all rows that point to the same list object.

Proposed fix for board.py:
--- original
return ["." * width] * height
+++ replacement
return [["."] * width for _ in range(height)]

Proposed fix for board.py:
--- original
def new_board(width, height):
    return ["." * width] * height
+++ replacement
def new_board(width, height):
    return [["."] * width for _ in range(height)]
````

### 09_cache_order

**Report:** The cache throws away values that I only just used. They should be kept, and the ones I haven't used for longest should go first.

````
Summary: The cache fails to update the usage order of items upon retrieval or update, causing the eviction logic to consistently drop the oldest inserted item regardless of recent use.
Confidence: high

Explanation:
The cache uses a standard Python dictionary which, while maintaining insertion order in recent Python versions, requires explicit manipulation (deletion and re-insertion) to mark an entry as Most Recently Used (MRU). The current implementations of `get` and `put` do not reorder the dictionary entries, meaning an item accessed or updated remains stuck at its original insertion position, making the `next(iter(self.values))` eviction logic always target the oldest item inserted.

Suspected locations:
  - cache.py: The get method retrieves a value but does not update its position to mark it as recently used.
  - cache.py: The put method overwrites a value but does not update its position to mark it as recently used if the key already exists.

Proposed fix for cache.py:
--- original
8 |     def get(self, key):
9 |         return self.values.get(key)
+++ replacement
8 |     def get(self, key):
9 |         if key in self.values:
10 |             value = self.values[key]
11 |             del self.values[key]
12 |             self.values[key] = value
13 |             return value
14 |         return None

Proposed fix for cache.py:
--- original
11 |     def put(self, key, value):
12 |         if key not in self.values and len(self.values) >= self.size:
13 |             oldest = next(iter(self.values))
14 |             del self.values[oldest]
15 |         self.values[key] = value
+++ replacement
11 |     def put(self, key, value):
12 |         if key in self.values:
13 |             del self.values[key]  # Remove old entry
14 |         
15 |         if len(self.values) >= self.size:
16 |             oldest = next(iter(self.values))
17 |             del self.values[oldest]
18 |         self.values[key] = value
````

### 10_meeting_times

**Report:** I have an all-day workshop from 9 to 17 and a short call from 10 to 11, but hours_busy() says I'm only busy for 2 hours.

````
Summary: The interval merging logic incorrectly updates the end time of a merged busy block, potentially truncating the total busy time.
Confidence: high

Explanation:
The `busy_times` function attempts to combine overlapping meetings. When an overlap is detected (line 5), the code updates the existing block by replacing its end time (blocks[-1][1]) with the end time of the current meeting (end). If the current meeting's end time is earlier than the existing block's end time, this operation incorrectly shrinks the resulting merged block. The end time must be the maximum of the current block's end time and the incoming meeting's end time.

Suspected locations:
  - meetings.py: This line implements the interval merging logic, but it overwrites the previous end time (blocks[-1][1]) instead of taking the maximum, leading to premature termination of the busy block.

Proposed fix for meetings.py:
--- original
            blocks[-1] = (blocks[-1][0], end)
+++ replacement
            blocks[-1] = (blocks[-1][0], max(blocks[-1][1], end))
````
