"""
Family Tree Desktop App — Entry point
"""

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow
from data.repository import Repository
from logic.tree_service import TreeService

SEED_PERSONS = [
    {"name": "Аскар",   "surname": "Жаксыбеков",  "gen": 0, "order": 0},
    {"name": "Дина",    "surname": "Жаксыбекова", "gen": 1, "order": 0},
    {"name": "Нурлан",  "surname": "Жаксыбеков",  "gen": 1, "order": 1},
    {"name": "Айгерим", "surname": "Сейткали",    "gen": 2, "order": 0},
    {"name": "Темiр",   "surname": "Сейткали",    "gen": 2, "order": 1},
]

SEED_EDGES = [(0, 1), (0, 2), (1, 3), (1, 4)]


def _seed(service: TreeService):
    """Populate DB with initial 5-node tree."""
    ids = [service.add_person(p) for p in SEED_PERSONS]
    for parent_idx, child_idx in SEED_EDGES:
        service.add_relationship({
            "person_id": ids[parent_idx],
            "related_person_id": ids[child_idx],
            "relationship_type": "parent",
        })


def main():
    """Entry point."""
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    db_path = os.path.join(os.path.dirname(__file__), "family_tree.db")
    repo = Repository(db_path)
    service = TreeService(repo)
    service.load()

    if not service.get_persons():
        _seed(service)

    window = MainWindow(service)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
