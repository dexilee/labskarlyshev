import random
from datetime import date
from pathlib import Path

from generators import completed_today, completion_percent, habit_names, long_streaks
from habits_data import MOTIVATIONS
from storage import load_habits, save_habits

DATA_FILE = Path(__file__).with_name("habits.json")


def mark_done(habit):
    habit["streak"] += 1
    habit["total"] += 1
    habit["best"] = max(habit["best"], habit["streak"])


def mark_skip(habit):
    habit["streak"] = 0


def add_habit(habits, name):
    name = name.strip()
    if not name or any(old.casefold() == name.casefold() for old in habit_names(habits)):
        return False
    habits.append({"name": name, "streak": 0, "best": 0, "total": 0})
    return True


def active_habits(habits):
    return [h["name"] for h in habits if h["total"] > 0]


def habit_names_upper(habits):
    return [name.upper() for name in habit_names(habits)]


def show_help():
    print("""list              список привычек
add <имя>         новая привычка
done <номер>      отметить выполнение
skip <номер>      пропустить и сбросить серию
status <номер>    счётчики выбранной привычки
active            привычки хотя бы с одним выполнением
today             выполнено сегодня
streaks <N>       текущая серия больше N
stats             процент выполненного за сегодня
marks             история отметок за этот запуск
motivation        случайная мотивация
help, exit        справка, выход""")


def main(path=DATA_FILE):
    try:
        habits = load_habits(path)
    except FileNotFoundError:
        habits = []
        print("Файл ещё не создан. Добавьте первую привычку командой add.")
    except (OSError, ValueError) as error:
        print(f"Не удалось загрузить привычки: {error}")
        return

    marks = []
    print("=== Трекер привычек ===\nВведите help для справки.")
    while True:
        try:
            parts = input("> ").strip().split(maxsplit=1)
        except EOFError:
            break
        if not parts:
            continue
        command = parts[0].lower()
        arg = parts[1] if len(parts) == 2 else ""
        day = date.today().isoformat()
        if command == "exit":
            print("До встречи!")
            break
        if command == "help":
            show_help()
        elif command == "list":
            if not habits:
                print("Список привычек пуст.")
            for i, h in enumerate(habits, 1):
                print(f"{i}. {h['name']} (серия: {h['streak']}, лучшая: {h['best']}, всего: {h['total']})")
        elif command == "motivation":
            print(random.choice(MOTIVATIONS))
        elif command == "active":
            print(", ".join(active_habits(habits)) or "Пока нет выполнений.")
        elif command == "today":
            print(", ".join(completed_today(habits, day)) or "Сегодня ещё ничего не выполнено.")
        elif command == "stats":
            print(f"Выполнено за сегодня: {completion_percent(habits, day):.1f}%")
        elif command == "streaks":
            try:
                limit = int(arg)
            except ValueError:
                print("Введите целое число: streaks <N>.")
                continue
            print(", ".join(long_streaks(habits, limit)) or "Подходящих привычек нет.")
        elif command == "marks":
            print("\n".join(marks) or "Отметок пока нет.")
        elif command in ("add", "status", "done", "skip"):
            # Изменения попадают в текущий список только после успешной записи.
            updated = [h.copy() for h in habits]
            if command == "add":
                if not add_habit(updated, arg):
                    print("Нужно непустое название без повтора.")
                    continue
                message = f"Добавлена привычка: {arg}."
            else:
                try:
                    number = int(arg)
                except ValueError:
                    number = 0
                if not 1 <= number <= len(habits):
                    print("Укажите номер привычки из list.")
                    continue
                habit = updated[number - 1]
                if command == "status":
                    print(f"{habit['name']}: серия {habit['streak']}, лучшая {habit['best']}, всего {habit['total']}.")
                    continue
                if command == "done":
                    if habit.get("done_on") == day:
                        print("Сегодня уже отмечено.")
                        continue
                    mark_done(habit)
                    habit["done_on"] = day
                    message = "Привычка выполнена."
                else:
                    mark_skip(habit)
                    habit["done_on"] = None
                    message = "Пропуск отмечен. Серия сброшена."
            try:
                save_habits(path, updated)
            except (OSError, ValueError) as error:
                print(f"Не удалось сохранить изменения: {error}")
                continue
            habits = updated
            if command in ("done", "skip"):
                marks.append(f"{command} {habit['name']}")
            print(message)
        else:
            print("Неизвестная команда. Введите help.")


if __name__ == "__main__":
    main()
