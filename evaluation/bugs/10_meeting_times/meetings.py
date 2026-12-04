def busy_times(meetings):
    """Combine overlapping (start, end) meetings into blocks of busy time."""
    blocks = []
    for start, end in sorted(meetings):
        if blocks and start <= blocks[-1][1]:
            blocks[-1] = (blocks[-1][0], end)
        else:
            blocks.append((start, end))
    return blocks


def hours_busy(meetings):
    return sum(end - start for start, end in busy_times(meetings))
