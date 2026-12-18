from datetime import date

import pytest

from models import Habit, HabitTracker, WeeklyHabit


def d(day):
    return date(2026, 12, day)


@pytest.mark.parametrize(
    "history, day, streak, rate",
    [
        ({}, 18, 0, 0.0),
        ({14: True, 15: True}, 15, 2, 100.0),
        ({14: True, 15: True}, 16, 2, 200 / 3),
        ({14: True, 15: True}, 17, 0, 50.0),
        ({14: True, 15: False, 16: True}, 16, 1, 200 / 3),
        ({14: True, 15: False}, 15, 0, 50.0),
        ({14: True, 16: True}, 16, 1, 200 / 3),
    ],
)
def test_daily_history(history, day, streak, rate):
    habit = Habit("Чтение", {d(key): value for key, value in history.items()})
    assert str(habit) == "Чтение"
    assert habit.streak(d(day)) == streak
    assert habit.completion_rate(d(day)) == pytest.approx(rate)


@pytest.mark.parametrize(
    "make_habit, expected",
    [
        (lambda history: Habit("Чтение", history), 300 / 7),
        (lambda history: WeeklyHabit("Чтение", 2, history), 100.0),
        (lambda history: WeeklyHabit("Чтение", 4, history), 50.0),
    ],
)
def test_polymorphic_tracker_stats(make_habit, expected):
    history = {d(13): True, d(14): True, d(16): True, d(20): True}
    tracker = HabitTracker([make_habit(history)])
    [(name, percent)] = tracker.stats(d(19))
    assert name == "Чтение"
    assert percent == pytest.approx(expected)


def test_skips_duplicates_and_read_only_properties():
    original = {d(13): True}
    habit = Habit(" Бег ", original)
    tracker = HabitTracker([habit])
    original.clear()
    assert habit.history == ((d(13), True),)
    assert tracker.names() == ["Бег"]
    assert tracker.done(1, d(14))
    assert not tracker.done(1, d(14))
    assert tracker.long_streaks(1, d(14)) == [habit]
    assert tracker.long_streaks(2, d(14)) == []
    assert tracker.completed(d(14)) == [habit]
    habit.mark_skip(d(14))
    assert habit.streak(d(14)) == 0
    assert tracker.habits == (habit,)
    for obj, attr in ((habit, "history"), (tracker, "habits"), (habit, "name")):
        with pytest.raises(AttributeError):
            setattr(obj, attr, None)


@pytest.mark.parametrize("goal", [-1, 0, 8, True, 2.0])
def test_bad_weekly_goal(goal):
    with pytest.raises(ValueError):
        WeeklyHabit("Спорт", goal)


def test_bad_indexes_and_duplicate_name():
    tracker = HabitTracker([Habit("Зарядка")])
    for number in (-1, 0, 2):
        with pytest.raises(ValueError):
            tracker.done(number, d(14))
    with pytest.raises(ValueError):
        tracker.add(Habit("зарядка"))
