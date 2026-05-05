"""
Relationship dialog — add a relationship between two persons.
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLabel, QComboBox, QPushButton, QHBoxLayout,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from ui.canvas import CRUST, SURFACE0, SURFACE1, SURFACE2, TEXT, SUBTEXT, LAVENDER, PINK, MANTLE

class RelationshipDialog(QDialog):
    """Modal to add a relationship from source to target person."""

    RELATIONSHIP_TYPES = ["parent", "child", "spouse", "sibling", "half-sibling", "adopted"]

    def __init__(self, source_person: dict, all_persons: dict[int, dict],
                 existing_relationships: list[dict], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add relationship")
        self.setFixedSize(360, 220)
        self.setStyleSheet(f"background-color: {SURFACE0.name()};")

        self._source_person = source_person
        self._source_id = source_person.get("person_id")
        self._all_persons = all_persons
        self._existing_relationships = existing_relationships

        self._setup_ui()

    def _setup_ui(self):
        """Build the dialog layout."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(10)

        # From (read-only)
        source_name = f"{self._source_person.get('name', '')} {self._source_person.get('surname', '')}".strip()
        from_label = self._make_label("From")
        from_value = QLabel(source_name)
        from_value.setStyleSheet(f"color: {TEXT.name()}; padding: 4px 8px;")
        form.addRow(from_label, from_value)

        # Type (dropdown)
        type_label = self._make_label("Type")
        self._type_combo = QComboBox()
        self._type_combo.addItems(self.RELATIONSHIP_TYPES)
        self._type_combo.setStyleSheet(self._make_combo_style())
        form.addRow(type_label, self._type_combo)

        # To (dropdown with all other persons)
        to_label = self._make_label("To")
        self._to_combo = QComboBox()
        self._populate_to_combo()
        self._to_combo.setStyleSheet(self._make_combo_style())
        form.addRow(to_label, self._to_combo)

        layout.addLayout(form)

        # Error label
        self._error_label = QLabel("")
        self._error_label.setStyleSheet(f"color: {PINK.name()}; font-size: 9px;")
        self._error_label.setVisible(False)
        layout.addWidget(self._error_label)

        layout.addStretch()

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        cancel_btn = self._make_button("Cancel", "secondary")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        add_btn = self._make_button("Add", "primary")
        add_btn.clicked.connect(self._on_add)
        btn_layout.addWidget(add_btn)

        layout.addLayout(btn_layout)

    def _make_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setFont(QFont("Segoe UI", 10))
        label.setStyleSheet(f"color: {TEXT.name()};")
        return label

    def _make_combo_style(self) -> str:
        return f"""
            QComboBox {{
                background-color: {MANTLE.name()};
                color: {TEXT.name()};
                border: 1px solid {SURFACE2.name()};
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 10px;
            }}
            QComboBox:focus {{
                border: 1px solid {LAVENDER.name()};
            }}
            QComboBox::drop-down {{
                border: none;
            }}
            QComboBox QAbstractItemView {{
                background-color: {MANTLE.name()};
                color: {TEXT.name()};
                selection-background-color: {SURFACE1.name()};
            }}
        """

    def _make_button(self, text: str, style: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setFont(QFont("Segoe UI", 10))

        if style == "primary":
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {LAVENDER.name()};
                    color: {CRUST.name()};
                    border: none;
                    border-radius: 6px;
                    padding: 6px 16px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    background-color: #c9c8ff;
                }}
            """)
        else:  # secondary
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {SURFACE1.name()};
                    color: {SUBTEXT.name()};
                    border: none;
                    border-radius: 6px;
                    padding: 6px 16px;
                }}
                QPushButton:hover {{
                    background-color: {SURFACE2.name()};
                }}
            """)

        return btn

    def _populate_to_combo(self):
        """Populate the 'To' dropdown with all persons except source."""
        # Build sorted list of persons (excluding source)
        persons_list = []
        for pid, person in self._all_persons.items():
            if pid != self._source_id:
                surname = person.get("surname", "")
                name = person.get("name", "")
                display_text = f"{surname} {name}".strip() if surname else name
                if not display_text:
                    display_text = "Unknown"
                persons_list.append((display_text, pid))

        persons_list.sort(key=lambda x: x[0])

        for display_text, pid in persons_list:
            self._to_combo.addItem(display_text, pid)

    def _on_add(self):
        """Add button clicked."""
        self._error_label.setVisible(False)

        target_id = self._to_combo.currentData()
        rel_type = self._type_combo.currentText()

        # Check if relationship already exists
        for rel in self._existing_relationships:
            if (rel["person_id"] == self._source_id and
                rel["related_person_id"] == target_id and
                rel["relationship_type"] == rel_type):
                self._error_label.setText("This relationship already exists")
                self._error_label.setVisible(True)
                return

        # Accept and store result
        self._result = {
            "person_id": self._source_id,
            "related_person_id": target_id,
            "relationship_type": rel_type,
        }
        self.accept()

    def get_result(self):
        """Return the relationship dict or None if cancelled."""
        return getattr(self, "_result", None)
