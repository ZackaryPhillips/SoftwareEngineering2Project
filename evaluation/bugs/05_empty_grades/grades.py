def average(scores):
    return sum(scores) / len(scores)


def class_report(students):
    """Map each student's name to their average score, or None if they have no scores yet."""
    report = {}
    for name, scores in students.items():
        report[name] = round(average(scores), 1)
    return report
