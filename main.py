from argparse import ArgumentParser
from pathlib import Path

from app import App
from json_tools import run_json_tools
from storage import Storage

DATA_FILE = Path(__file__).with_name("habits.json")


def main():
    parser = ArgumentParser(description="Трекер привычек и дополнительные задачи JSON/XML.")
    parser.add_argument("mode", nargs="?", choices=("tracker", "json"), default="tracker")
    parser.add_argument("--data", type=Path, default=DATA_FILE, help="Путь к файлу привычек.")
    args = parser.parse_args()
    if args.mode == "json":
        try:
            run_json_tools()
        except (EOFError, KeyboardInterrupt):
            print("\nРабота завершена.")
    else:
        App(Storage(args.data)).run()


if __name__ == "__main__":
    main()
