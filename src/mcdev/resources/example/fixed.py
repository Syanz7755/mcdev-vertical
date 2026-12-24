"""Isolated teaching patch. Never applied to user files."""
def mean(values):
    if not values:
        raise ValueError("empty input")
    return sum(values) / len(values)
