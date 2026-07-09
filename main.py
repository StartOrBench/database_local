import sys

from python import db_destroy, db_fresh, db_setup, data_fetch, nfl_data_cleaning, db_seed, db_create, db_clear
from dataclasses import dataclass
from typing import Callable

def destroy_db() -> None:
    print("Clearing DB...")
    if input("Taking this action will wipe all data. Type 'yes' to confirm: ").strip() != "yes":
        print("Aborted.")
        return

    db_destroy.main()
    print("DB cleared.")

def create_new_db() -> None:
    print("Creating new DB...")
    db_create.main()
    print("Finished :)")

def clear_db() -> None:
    if input("Taking this action will remove all values from tables. Types 'yes' to confirm:").strip() != "yes":
        print("Aborted")
        return
    print("Wiping DB...")
    db_clear.main()
    print("Finished :)")

def seed_db() -> None:
    print("Seeding DB... ")
    data_fetch.main()
    nfl_data_cleaning.main()
    db_seed.main()

    print("Finished :)")

def pull_new_week() -> None:
    print("Pulling new week... TO DO ")


# --- Menu wiring -------------------------------------------------------------

@dataclass(frozen=True)
class MenuItem:
    label: str
    action:Callable[[], None]

MENU: list[MenuItem] = [
    MenuItem("Destroy DB", destroy_db),
    MenuItem("Clear table data", clear_db),
    MenuItem("Create new DB", create_new_db),
    MenuItem("Seed DB", seed_db),
    MenuItem("Pull New Week", pull_new_week),
]

def render_menu() -> None:
    print("\n=== SOB Admin ===")
    for i, item in enumerate(MENU, start=1):
        print(f"{i}. {item.label}")
    print("   0. Exit")


def main() -> None:
    while True:
        render_menu()
        choice = input("> ").strip()
        if choice in ("0", "q", "quit", "exit", "end"):
            print("Bye.")
            break
        if not choice.isdigit() or not (1<= int(choice) <= len(MENU)):
            print("Invalid choice, try again.")
            continue
        item = MENU[int(choice) -1]
        try:
            item.action()
        except KeyboardInterrupt:
            print("\nCancelled.")
        except Exception as e:
            print(f"Error running '{item.label}: {e}")

if __name__ == '__main__':
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nInterrupted.")
        sys.exit(0)