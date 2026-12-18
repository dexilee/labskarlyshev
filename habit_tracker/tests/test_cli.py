import os
from pathlib import Path
import subprocess
import sys

from storage import load_habits

APP = Path(__file__).resolve().parents[1]
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}


def run_tracker(folder, commands):
    result = subprocess.run(
        [sys.executable, "-B", "-c",
         "import sys; sys.path.insert(0, sys.argv[1]); from main import main; main('habits.json')", str(APP)],
        cwd=folder, input=commands, capture_output=True, encoding="utf-8", env=ENV, check=True,
    )
    return result.stdout


def test_tracker_restarts(tmp_path):
    text = run_tracker(tmp_path, "stats\nadd Бег\nadd Сон\ndone 1\ndone 1\nstats\nexit\n")
    assert "0.0%" in text and "50.0%" in text
    assert "Сегодня уже отмечено" in text
    second = run_tracker(tmp_path, "today\nstreaks 0\nstats\nskip 1\nstats\nexit\n")
    assert "Бег" in second and "50.0%" in second and "0.0%" in second
    assert load_habits(tmp_path / "habits.json")[0]["total"] == 1


def test_no_overwrite_on_error(tmp_path):
    path = tmp_path / "habits.json"
    path.write_text("{", encoding="utf-8")
    assert "Не удалось загрузить" in run_tracker(tmp_path, "add Бег\n")
    assert path.read_text(encoding="utf-8") == "{"


def test_json_tools_cli():
    result = subprocess.run(
        [sys.executable, "-B", str(APP / "json_tools.py")],
        input="json\n{\n", capture_output=True, encoding="utf-8", env=ENV, check=True,
    )
    assert "Некорректный JSON" in result.stdout
