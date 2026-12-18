import json
from datetime import date

import pytest

from models import Habit, HabitTracker, WeeklyHabit
from storage import Storage


def test_round_trip_daily_weekly(tmp_path):
    day = date.today()
    tracker = HabitTracker([Habit("Чтение", {day: False}), WeeklyHabit("Бег", 3, {day: True})])
    path = tmp_path / "habits.json"
    storage = Storage(path)
    storage.save(tracker)
    restored = storage.load()
    assert restored.names() == tracker.names()
    assert [habit.history for habit in restored.habits] == [habit.history for habit in tracker.habits]
    assert isinstance(restored.habits[1], WeeklyHabit)
    assert restored.habits[1].goal == 3
    assert restored.stats(day) == tracker.stats(day)
    assert json.loads(path.read_text(encoding="utf-8"))[1]["done_on"] == day.isoformat()


def test_reads_legacy_with_bom_without_fabricating_dates(tmp_path):
    row = dict(name="Бег", streak=2, best=4, total=9, done_on="2026-12-14")
    path = tmp_path / "habits.json"
    path.write_text(json.dumps([row]), encoding="utf-8-sig")
    storage = Storage(path)
    old = storage.load()
    habit = old.habits[0]
    day = date(2026, 12, 14)
    assert habit.history == ((day, True),)
    assert habit.streak(day) == 2
    assert (habit.total, habit.best) == (9, 4)
    storage.save(old)
    restored = storage.load().habits[0]
    assert restored.history == habit.history
    assert restored.earlier_counts == habit.earlier_counts


@pytest.mark.parametrize("raw", ["{", "{}", "[7]", '[{"name": "a", "total": true}]'])
def test_invalid_json_and_structure_raise(tmp_path, raw):
    path = tmp_path / "habits.json"
    path.write_text(raw, encoding="utf-8")
    with pytest.raises(ValueError):
        Storage(path).load()
    assert path.read_text(encoding="utf-8") == raw


def test_missing_and_empty_files(tmp_path):
    path = tmp_path / "habits.json"
    storage = Storage(path)
    with pytest.raises(FileNotFoundError):
        storage.load()
    storage.save(HabitTracker())
    assert storage.load().habits == ()


def test_replace_failure_preserves_old_file(tmp_path, monkeypatch):
    path = tmp_path / "habits.json"
    path.write_text("[]", encoding="utf-8")

    def fail(_temp, _path):
        raise OSError("проверка сбоя записи")

    monkeypatch.setattr(type(path), "replace", fail)
    with pytest.raises(OSError):
        Storage(path).save(HabitTracker([Habit("Бег")]))
    assert path.read_text(encoding="utf-8") == "[]"
    assert list(tmp_path.iterdir()) == [path]
