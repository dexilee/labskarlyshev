import json

import pytest

from storage import load_habits, save_habits


@pytest.fixture
def path(tmp_path):
    return tmp_path / "habits.json"


@pytest.mark.parametrize("names", [[], ["Вода"], ["Вода", "Чтение"]])
def test_round_trip(path, names):
    habits = [{"name": n, "streak": 1, "best": 3, "total": 5, "done_on": "2026-11-21"} for n in names]
    save_habits(path, habits)
    assert load_habits(path) == habits
    assert json.loads(path.read_text(encoding="utf-8")) == habits


def test_bad_json(path):
    path.write_text("{", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        load_habits(path)


@pytest.mark.parametrize("data", [{}, [None], [{"name": "Вода"}],
    [{"name": "A", "streak": 3, "best": 1, "total": 1}]])
def test_wrong_shape(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        load_habits(path)


def test_missing(path):
    with pytest.raises(FileNotFoundError):
        load_habits(path)
