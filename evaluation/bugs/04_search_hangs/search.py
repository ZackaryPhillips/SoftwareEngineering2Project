def find(numbers, target):
    """Binary search. Return the position of target in a sorted list, or -1."""
    low = 0
    high = len(numbers) - 1
    while low <= high:
        middle = (low + high) // 2
        if numbers[middle] == target:
            return middle
        if numbers[middle] < target:
            low = middle
        else:
            high = middle - 1
    return -1
