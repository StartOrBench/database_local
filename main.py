import sys
import questionary
from python import (
    db_destroy,
    db_fresh,
    db_setup,
    data_fetch,
    nfl_clean,
    nfl_seed,
    db_create,
    db_clear,
)
from dataclasses import dataclass
from typing import Callable
import logging

logger = logging.getLogger(__name__)


# --- Action handlers ---------------------------------------------------------

def destroy_db() -> None:
    if not questionary.confirm(
        "Taking this action will wipe all data. Are you sure?",
        default=False,
    ).ask():
        print("Aborted.")
        return
    print("Destroying DB...")
    db_destroy.main()
    print("DB destroyed.")


def clear_db() -> None:
    if not questionary.confirm(
        "Taking this action will remove all values from tables. Are you sure?",
        default=False,
    ).ask():
        print("Aborted.")
        return
    print("Wiping DB...")
    db_clear.main()
    print("Finished :)")


def create_new_db() -> None:
    print("Creating new DB...")
    db_create.main()
    print("Finished :)")


def seed_db() -> None:
    print("Seeding DB...")
    data_fetch.main()
    nfl_clean.main()
    nfl_seed.main()
    print("Finished :)")


def pull_new_week() -> None:
    print("Pulling new week... TO DO")


# --- Menu wiring -------------------------------------------------------------

@dataclass(frozen=True)
class MenuItem:
    label: str
    action: Callable[[], None]


MENU: list[MenuItem] = [
    MenuItem("Destroy DB", destroy_db),
    MenuItem("Clear table data", clear_db),
    MenuItem("Create new DB", create_new_db),
    MenuItem("Seed DB", seed_db),
    MenuItem("Pull New Week", pull_new_week),
]

EXIT = "Exit"


def main() -> None:
    labels = [item.label for item in MENU]
    while True:
        choice = questionary.select(
            "=== SOB Admin ===",
            choices=[*labels, EXIT],
        ).ask()

        # None = user pressed Ctrl-C at the menu
        if choice is None or choice == EXIT:
            print("Bye.")
            break

        item = next(m for m in MENU if m.label == choice)
        try:
            item.action()
        except KeyboardInterrupt:
            print("\nCancelled.")
        except Exception as e:
            # don't let one failed action kill the loop
            logger.error(f"Error running '{item.label}': {e}")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nInterrupted.")
        sys.exit(0)