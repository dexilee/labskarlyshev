from datetime import date, timedelta


class Habit:
    def __init__(self, name, history=None, *, earlier_total=0, earlier_best=0,
                 earlier_streak=0):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Название привычки не может быть пустым.")
        if not all(type(count) is int for count in (earlier_total, earlier_best, earlier_streak)):
            raise ValueError("Счётчики должны быть целыми числами.")
        if not 0 <= earlier_streak <= earlier_best <= earlier_total:
            raise ValueError("Счётчики прошлых отметок не согласованы.")
        self._name = name.strip()
        self._history = dict(history) if history is not None else {}
        for day, done in self._history.items():
            if type(day) is not date or type(done) is not bool:
                raise ValueError("История должна содержать даты и отметки выполнения.")
        self._earlier = (earlier_total, earlier_best, earlier_streak)

    @property
    def name(self):
        return self._name

    @property
    def history(self):
        return tuple(sorted(self._history.items()))

    @property
    def earlier_counts(self):
        return self._earlier

    @property
    def total(self):
        return self._earlier[0] + sum(self._history.values())

    @property
    def best(self):
        best = self._earlier[1]
        previous = None
        current = self._earlier[2]
        for day, done in self.history:
            adjacent = previous is None or (day - previous).days == 1
            current = (current if adjacent else 0) + 1 if done else 0
            best = max(best, current)
            previous = day
        return best

    def __str__(self):
        return self.name

    def is_done(self, day):
        return self._history.get(day, False)

    def _record(self, day, done):
        if not self._history:
            # Без известной прошлой даты новая серия начинается с нуля.
            self._earlier = self._earlier[:2] + (0,)
        self._history[day] = done

    def mark_done(self, day=None):
        day = date.today() if day is None else day
        if type(day) is not date:
            raise ValueError("Укажите дату отметки.")
        if self.is_done(day):
            return False
        self._record(day, True)
        return True

    def mark_skip(self, day=None):
        day = date.today() if day is None else day
        if type(day) is not date:
            raise ValueError("Укажите дату отметки.")
        self._record(day, False)

    def streak(self, day=None):
        day = date.today() if day is None else day
        if not self._history:
            return self._earlier[2]
        first = min(self._history)
        # Текущая серия ещё не прервана, пока сегодняшний день не закончился.
        if day not in self._history and day > date.min:
            day -= timedelta(days=1)
        count = 0
        while self.is_done(day):
            count += 1
            if day == first:
                return count + self._earlier[2]
            day -= timedelta(days=1)
        return count

    def completion_rate(self, day=None):
        day = date.today() if day is None else day
        days = [marked for marked in self._history if marked <= day]
        if not days:
            return 0.0
        return 100 * sum(self._history[marked] for marked in days) / ((day - min(days)).days + 1)


class WeeklyHabit(Habit):
    def __init__(self, name, goal, history=None, **earlier):
        if type(goal) is not int or not 1 <= goal <= 7:
            raise ValueError("Недельная норма должна быть от 1 до 7.")
        super().__init__(name, history, **earlier)
        self._goal = goal

    @property
    def goal(self):
        return self._goal

    def completion_rate(self, day=None):
        day = date.today() if day is None else day
        start = day - timedelta(days=day.weekday())
        done = sum(value for marked, value in self._history.items() if start <= marked <= day)
        return min(100.0, 100 * done / self.goal)


class HabitTracker:
    def __init__(self, habits=()):
        self._habits = []
        for habit in habits:
            self.add(habit)

    @property
    def habits(self):
        return tuple(self._habits)

    def add(self, habit):
        if not isinstance(habit, Habit):
            raise TypeError("Ожидается объект Habit.")
        if any(other.name.casefold() == habit.name.casefold() for other in self._habits):
            raise ValueError("Привычка с таким названием уже есть.")
        self._habits.append(habit)

    def get(self, number):
        if not 1 <= number <= len(self._habits):
            raise ValueError("Укажите номер привычки из list.")
        return self._habits[number - 1]

    def done(self, number, day=None):
        return self.get(number).mark_done(day)

    def completed(self, day=None):
        day = date.today() if day is None else day
        return [habit for habit in self._habits if habit.is_done(day)]

    def long_streaks(self, limit, day=None):
        return [habit for habit in self._habits if habit.streak(day) > limit]

    def names(self):
        return [habit.name for habit in self._habits]

    def stats(self, day=None):
        return [(habit.name, habit.completion_rate(day)) for habit in self._habits]
