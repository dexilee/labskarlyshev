def habit_names(habits):
    return [h["name"] for h in habits]


def completed_today(habits, day):
    return [h["name"] for h in habits if h.get("done_on") == day]


def long_streaks(habits, limit):
    # Полное условие отмечает подходящие привычки, фильтр убирает пропуски.
    selected = [h["name"] if h["streak"] > limit else None for h in habits]
    return [name for name in selected if name is not None]


def completion_percent(habits, day):
    done = len(completed_today(habits, day))
    return 100 * done / len(habits) if habits else 0
