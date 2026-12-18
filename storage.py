import json
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

from models import Habit, HabitTracker, WeeklyHabit


class Storage:
    def __init__(self, path):
        self._path = Path(path)

    def load(self):
        with self._path.open(encoding="utf-8-sig") as file:
            rows = json.load(file)
        if not isinstance(rows, list):
            raise ValueError("В habits.json нужен список привычек.")
        return HabitTracker(self._decode(row) for row in rows)

    @staticmethod
    def _parse_day(value):
        if not isinstance(value, str):
            raise ValueError("Неверная дата отметки.")
        day = date.fromisoformat(value)
        if day.isoformat() != value:
            raise ValueError("Дата отметки должна быть в формате ГГГГ-ММ-ДД.")
        return day

    def _decode(self, row):
        if not isinstance(row, dict):
            raise ValueError("Привычка должна быть объектом.")
        total, best, streak = (row.get(key) for key in ("total", "best", "streak"))
        if any(type(value) is not int for value in (total, best, streak)):
            raise ValueError("Счётчики должны быть целыми числами.")
        if not 0 <= streak <= best <= total:
            raise ValueError("Счётчики не согласованы.")

        history = {}
        last = self._parse_day(row["done_on"]) if row.get("done_on") is not None else None
        if "history" in row:
            if not isinstance(row["history"], dict):
                raise ValueError("История привычки должна быть объектом JSON.")
            history = {self._parse_day(day): done for day, done in row["history"].items()}
            earlier = row.get("earlier", [0, 0, 0])
            if not isinstance(earlier, list) or len(earlier) != 3:
                raise ValueError("Некорректные данные предыдущей версии.")
        else:
            # В работе № 5 хранилась только одна точная дата. Остальные не додумываем.
            earlier = [total, best, streak]
            if last is not None:
                if total < 1:
                    raise ValueError("Есть дата отметки, но нет ни одного выполнения.")
                history[last] = True
                earlier = [total - 1, min(best, total - 1), max(0, streak - 1)]

        options = dict(earlier_total=earlier[0], earlier_best=earlier[1], earlier_streak=earlier[2])
        kind = row.get("kind", "daily")
        if kind == "weekly":
            return WeeklyHabit(row.get("name"), row.get("goal"), history, **options)
        if kind == "daily":
            return Habit(row.get("name"), history, **options)
        raise ValueError(f"Неизвестный тип привычки: {kind!r}.")

    @staticmethod
    def _encode(habit, today):
        history = habit.history
        row = {
            "name": habit.name,
            "streak": habit.streak(today),
            "best": habit.best,
            "total": habit.total,
            "done_on": history[-1][0].isoformat() if history and history[-1][1] else None,
            "history": {day.isoformat(): done for day, done in history},
        }
        if any(habit.earlier_counts):
            row["earlier"] = list(habit.earlier_counts)
        if isinstance(habit, WeeklyHabit):
            row.update(kind="weekly", goal=habit.goal)
        return row

    def save(self, tracker):
        today = date.today()
        rows = [self._encode(habit, today) for habit in tracker.habits]
        temp = None
        try:
            # Не заменяем старый файл, пока новый JSON не записан и не закрыт.
            with NamedTemporaryFile(
                mode="w", dir=self._path.parent, encoding="utf-8", delete=False
            ) as file:
                temp = Path(file.name)
                json.dump(rows, file, ensure_ascii=False, indent=2)
                file.write("\n")
            temp.replace(self._path)
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
