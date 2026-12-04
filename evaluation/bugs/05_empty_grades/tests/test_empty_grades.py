from grades import class_report

def test_student_without_scores():
    assert class_report({"Ann": [90, 85], "Bob": []}) == {"Ann": 87.5, "Bob": None}

def test_normal_report():
    assert class_report({"Ann": [90, 85]}) == {"Ann": 87.5}

def test_zero_is_a_score():
    assert class_report({"Ann": [0]}) == {"Ann": 0}
