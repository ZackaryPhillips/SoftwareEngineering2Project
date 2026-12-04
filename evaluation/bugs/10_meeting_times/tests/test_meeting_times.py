from meetings import busy_times, hours_busy

def test_meeting_inside_another():
    assert hours_busy([(9, 17), (10, 11)]) == 8

def test_overlapping():
    assert busy_times([(9, 11), (10, 12)]) == [(9, 12)]

def test_separate():
    assert busy_times([(13, 14), (9, 10)]) == [(9, 10), (13, 14)]
