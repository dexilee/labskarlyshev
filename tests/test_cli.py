import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run(commands, *args):
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(ROOT / "main.py"), *args],
        input=commands, capture_output=True, encoding="utf-8", check=True, timeout=10,
    ).stdout


def test_tracker_from_main(tmp_path):
    path = str(tmp_path / "habits.json")
    out = run("weekly 2 Бег\ndone 1\ndone 1\ndone -3\nstats\nexit\n", "--data", path)
    assert "Привычка выполнена." in out
    assert "Сегодня уже отмечено." in out
    assert "Укажите номер привычки" in out
    assert "Бег: 50.0%" in out
    assert "До встречи!" in out
    assert "Бег" in run("today\n", "--data", path)


def test_json_tools_from_main():
    out = run(f"scan\n{ROOT / 'examples/data'}\n", "json")
    assert '"archive/settings.json"' in out
    assert "broken.json" in out
    assert '<value type="array">' in run("json\n[true, null]\n", "json")


def test_bad_file_is_not_overwritten(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{", encoding="utf-8")
    assert "Не удалось загрузить" in run("add Чтение\n", "--data", str(path))
    assert path.read_text(encoding="utf-8") == "{"


def test_preserves_seeded_lab5_data(tmp_path):

    seed_text = (ROOT / "habits.json").read_text(encoding="utf-8")
    seeded = json.loads(seed_text)
    old_path = tmp_path / "habits.json"
    old_path.write_text(seed_text, encoding="utf-8")
    out = run("list\ndone 1\nexit\n", "--data", str(old_path))
    assert all(row["name"] in out for row in seeded)
    migrated = json.loads(old_path.read_text(encoding="utf-8"))
    assert [row["name"] for row in migrated] == [row["name"] for row in seeded]
    assert migrated[0]["total"] == 1
    assert len(migrated[0]["history"]) == 1
    assert all(row["total"] == 0 for row in migrated[1:])
