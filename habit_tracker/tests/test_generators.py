import pytest

from generators import completed_today, completion_percent, habit_names, long_streaks


@pytest.fixture
def habits():
    return [
        {"name": "Вода", "streak": 5, "done_on": "2026-11-21"},
        {"name": "Сон", "streak": 1, "done_on": "2026-11-20"},
        {"name": "Бег", "streak": 0},
    ]


@pytest.mark.parametrize("day,expected", [
    ("2026-11-21", ["Вода"]), ("2026-11-20", ["Сон"]), ("2026-11-22", []),
])
def test_today(habits, day, expected):
    assert completed_today(habits, day) == expected


@pytest.mark.parametrize("limit,expected", [
    (0, ["Вода", "Сон"]), (1, ["Вода"]), (5, []),
])
def test_streak(habits, limit, expected):
    assert long_streaks(habits, limit) == expected


@pytest.mark.parametrize("done,total", [(0, 0), (0, 2), (1, 3), (2, 2)])
def test_percent(done, total):
    rows = [{"name": str(i), "done_on": "2026-11-21" if i < done else None} for i in range(total)]
    expected = 100 * done / total if total else 0
    assert completion_percent(rows, "2026-11-21") == pytest.approx(expected)


def test_names(habits):
    assert habit_names(habits) == ["Вода", "Сон", "Бег"]
