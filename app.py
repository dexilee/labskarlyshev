import random
from copy import deepcopy
from datetime import date

from habits_data import MOTIVATIONS
from models import Habit, HabitTracker, WeeklyHabit


class App:
    def __init__(self, storage):
        self._storage = storage
        self._tracker = HabitTracker()
        self._marks = []

    def run(self):
        try:
            self._tracker = self._storage.load()
        except FileNotFoundError:
            print("Файл ещё не создан. Добавьте первую привычку командой add.")
        except (OSError, ValueError) as error:
            print(f"Не удалось загрузить привычки: {error}")
            return

        print("=== Трекер привычек ===\nВведите help для справки.")
        while True:
            try:
                parts = input("> ").strip().split(maxsplit=1)
            except (EOFError, KeyboardInterrupt):
                break
            if not parts:
                continue
            command = parts[0].lower()
            arg = parts[1] if len(parts) == 2 else ""
            if command == "exit":
                print("До встречи!")
                break
            try:
                self._execute(command, arg, date.today())
            except (OSError, ValueError) as error:
                print(f"Ошибка: {error}")

    @staticmethod
    def _show_help():
        print("""list                  список привычек
add <имя>             новая ежедневная привычка
weekly <1–7> <имя>    привычка с недельной нормой
done <номер>          отметить выполнение
skip <номер>          отметить пропуск и сбросить серию
status <номер>        счётчики и процент выполнения привычки
active                привычки хотя бы с одним выполнением
today                 выполнено сегодня
streaks <N>           текущая серия больше N
stats                 статистика по списку и отдельным привычкам
marks                 история отметок за этот запуск
motivation            случайная мотивация
help, exit            справка, выход""")

    @staticmethod
    def _number(arg):
        try:
            return int(arg)
        except ValueError:
            raise ValueError("Введите целое число.") from None

    @staticmethod
    def _describe(habit, day):
        return f"{habit}: серия {habit.streak(day)}, лучшая {habit.best}, всего {habit.total}"

    @staticmethod
    def _show_habits(habits, empty):
        print(", ".join(str(habit) for habit in habits) or empty)

    def _execute(self, command, arg, day):
        tracker = self._tracker
        if command in ("add", "weekly", "done", "skip"):
            self._change(command, arg, day)
        elif command == "help":
            self._show_help()
        elif command == "list":
            if not tracker.habits:
                print("Список привычек пуст.")
            for i, habit in enumerate(tracker.habits, 1):
                print(f"{i}. {self._describe(habit, day)}")
        elif command == "status":
            habit = tracker.get(self._number(arg))
            print(f"{self._describe(habit, day)}; выполнение {habit.completion_rate(day):.1f}%.")
        elif command == "active":
            active = [habit for habit in tracker.habits if habit.total > 0]
            self._show_habits(active, "Пока нет выполнений.")
        elif command == "today":
            self._show_habits(tracker.completed(day), "Сегодня ещё ничего не выполнено.")
        elif command == "streaks":
            limit = self._number(arg)
            if limit < 0:
                raise ValueError("Длина серии не может быть отрицательной.")
            self._show_habits(tracker.long_streaks(limit, day), "Подходящих привычек нет.")
        elif command == "stats":
            count = len(tracker.habits)
            today = 100 * len(tracker.completed(day)) / count if count else 0
            print(f"Выполнено за сегодня: {today:.1f}%")
            for name, percent in tracker.stats(day):
                print(f"{name}: {percent:.1f}%")
        elif command == "marks":
            print("\n".join(self._marks) or "Отметок пока нет.")
        elif command == "motivation":
            print(random.choice(MOTIVATIONS))
        else:
            print("Неизвестная команда. Введите help.")

    def _change(self, command, arg, day):
        # После ошибки записи в памяти остаётся состояние с диска.
        updated = deepcopy(self._tracker)
        mark = None
        if command == "add":
            habit = Habit(arg)
            updated.add(habit)
            message = f"Добавлена привычка: {habit}."
        elif command == "weekly":
            parts = arg.split(maxsplit=1)
            if len(parts) != 2:
                raise ValueError("Используйте weekly <1–7> <имя>.")
            habit = WeeklyHabit(parts[1], self._number(parts[0]))
            updated.add(habit)
            message = f"Добавлена привычка: {habit} (норма {habit.goal} за неделю)."
        else:
            number = self._number(arg)
            habit = updated.get(number)
            if command == "done":
                if not updated.done(number, day):
                    print("Сегодня уже отмечено.")
                    return
                message = "Привычка выполнена."
            else:
                habit.mark_skip(day)
                message = "Пропуск отмечен. Серия сброшена."
            mark = f"{command} {habit}"
        self._storage.save(updated)
        self._tracker = updated
        if mark is not None:
            self._marks.append(mark)
        print(message)
