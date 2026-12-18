import json
from datetime import date
from pathlib import Path


def check_habits(habits):
    if not isinstance(habits, list):
        raise ValueError("В habits.json нужен список привычек.")
    names = set()
    for habit in habits:
        if not isinstance(habit, dict):
            raise ValueError("Привычка должна быть объектом.")
        name = habit.get("name")
        if not isinstance(name, str) or not name.strip() or name.casefold() in names:
            raise ValueError("Пустое или повторяющееся название привычки.")
        names.add(name.casefold())
        for field in ("streak", "best", "total"):
            if type(habit.get(field)) is not int or habit[field] < 0:
                raise ValueError(f"{name}: неверное поле {field}.")
        if not habit["streak"] <= habit["best"] <= habit["total"]:
            raise ValueError(f"{name}: счётчики не согласованы.")
        day = habit.get("done_on")
        if day is not None:
            if not isinstance(day, str) or date.fromisoformat(day).isoformat() != day:
                raise ValueError(f"{name}: неверная дата отметки.")


def load_habits(path):
    with Path(path).open(encoding="utf-8-sig") as file:
        habits = json.load(file)
    check_habits(habits)
    return habits


def save_habits(path, habits):
    path = Path(path)
    check_habits(habits)
    # Старый файл остаётся целым, пока новый не записан полностью.
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as file:
        json.dump(habits, file, ensure_ascii=False, indent=2)
        file.write("\n")
    temp.replace(path)
