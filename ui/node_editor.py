"""
Node editor panel — add/edit person form.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QTextEdit,
    QPushButton, QMessageBox, QListWidget, QListWidgetItem, QFrame, QFileDialog,
    QScrollArea,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QPixmap, QIcon

from ui.canvas import (
    CRUST, BASE, SURFACE0, SURFACE1, SURFACE2, SUBTEXT, TEXT, LAVENDER, PINK, MANTLE, TEAL
)

PANEL_WIDTH = 280


class NodeEditorPanel(QWidget):
    """Side panel for adding/editing persons."""
    person_saved = pyqtSignal(int, dict)    # (person_id or -1, data_dict)
    person_deleted = pyqtSignal(int)        # person_id
    relationships_changed = pyqtSignal()    # emitted after relationship changes

    def __init__(self, tree_service, parent=None):
        super().__init__(parent)
        self._service = tree_service
        self.setFixedWidth(PANEL_WIDTH)
        self.setStyleSheet(f"background-color: {SURFACE0.name()};")
        self.setVisible(False)

        self._person_id = None  # None if add mode, otherwise int
        self._setup_ui()

    def _setup_ui(self):
        """Build the form layout."""
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(f"background-color: {SURFACE0.name()}; border: none;")
        outer_layout.addWidget(scroll)

        inner_widget = QWidget()
        inner_widget.setStyleSheet(f"background-color: {SURFACE0.name()};")
        scroll.setWidget(inner_widget)

        layout = QVBoxLayout(inner_widget)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Title
        self._title = QLabel("Add person")
        title_font = QFont("Segoe UI", 11)
        title_font.setBold(True)
        self._title.setFont(title_font)
        self._title.setStyleSheet(f"color: {TEXT.name()};")
        layout.addWidget(self._title)

        # Name field (required)
        name_label = QLabel("Name *")
        name_label.setFont(self._make_label_font())
        name_label.setStyleSheet(f"color: {SUBTEXT.name()};")
        layout.addWidget(name_label)

        self._name_input = self._make_line_edit()
        layout.addWidget(self._name_input)

        # Error label (hidden by default)
        self._name_error = QLabel("")
        self._name_error.setStyleSheet(f"color: {PINK.name()}; font-size: 9px;")
        self._name_error.setVisible(False)
        layout.addWidget(self._name_error)

        # Surname
        sur_label = QLabel("Surname")
        sur_label.setFont(self._make_label_font())
        sur_label.setStyleSheet(f"color: {SUBTEXT.name()};")
        layout.addWidget(sur_label)
        self._surname_input = self._make_line_edit()
        layout.addWidget(self._surname_input)

        # When born
        born_label = QLabel("When born")
        born_label.setFont(self._make_label_font())
        born_label.setStyleSheet(f"color: {SUBTEXT.name()};")
        layout.addWidget(born_label)
        self._when_born_input = self._make_line_edit()
        self._when_born_input.setPlaceholderText("YYYY or ~1940s")
        layout.addWidget(self._when_born_input)

        # When died
        died_label = QLabel("When died")
        died_label.setFont(self._make_label_font())
        died_label.setStyleSheet(f"color: {SUBTEXT.name()};")
        layout.addWidget(died_label)
        self._when_died_input = self._make_line_edit()
        self._when_died_input.setPlaceholderText("YYYY or leave blank")
        layout.addWidget(self._when_died_input)

        # Where born
        where_born_label = QLabel("Where born")
        where_born_label.setFont(self._make_label_font())
        where_born_label.setStyleSheet(f"color: {SUBTEXT.name()};")
        layout.addWidget(where_born_label)
        self._where_born_input = self._make_line_edit()
        layout.addWidget(self._where_born_input)

        # Where died
        where_died_label = QLabel("Where died")
        where_died_label.setFont(self._make_label_font())
        where_died_label.setStyleSheet(f"color: {SUBTEXT.name()};")
        layout.addWidget(where_died_label)
        self._where_died_input = self._make_line_edit()
        layout.addWidget(self._where_died_input)

        # Notes
        notes_label = QLabel("Notes")
        notes_label.setFont(self._make_label_font())
        notes_label.setStyleSheet(f"color: {SUBTEXT.name()};")
        layout.addWidget(notes_label)
        self._notes_input = QTextEdit()
        self._notes_input.setFixedHeight(70)
        self._notes_input.setStyleSheet(self._make_textarea_style())
        layout.addWidget(self._notes_input)

        # Relationships section (visible only in edit mode)
        rels_sep = QFrame()
        rels_sep.setFrameShape(QFrame.Shape.HLine)
        rels_sep.setStyleSheet(f"color: {SURFACE2.name()};")
        self._rels_sep = rels_sep
        rels_sep.setVisible(False)
        layout.addWidget(rels_sep)

        rels_label = QLabel("Relationships")
        rels_label.setFont(self._make_label_font())
        rels_label.setStyleSheet(f"color: {TEXT.name()};")
        self._rels_label = rels_label
        rels_label.setVisible(False)
        layout.addWidget(rels_label)

        self._rel_list = QListWidget()
        self._rel_list.setFixedHeight(120)
        self._rel_list.setStyleSheet(f"""
            QListWidget {{
                background-color: {MANTLE.name()};
                color: {TEXT.name()};
                border: 1px solid {SURFACE2.name()};
                border-radius: 6px;
            }}
            QListWidget::item {{
                padding: 4px;
                height: 28px;
            }}
            QListWidget::item:selected {{
                background-color: {SURFACE1.name()};
                color: {LAVENDER.name()};
            }}
        """)
        self._rel_list.setVisible(False)
        layout.addWidget(self._rel_list)

        rel_btn_layout = QHBoxLayout()
        rel_btn_layout.setSpacing(8)
        self._add_rel_btn = self._make_relationship_button("＋ Add relationship", "add_rel")
        self._add_rel_btn.clicked.connect(self._on_add_relationship)
        self._add_rel_btn.setVisible(False)
        rel_btn_layout.addWidget(self._add_rel_btn)

        self._remove_rel_btn = self._make_relationship_button("✕ Remove selected", "remove_rel")
        self._remove_rel_btn.clicked.connect(self._on_remove_relationship)
        self._remove_rel_btn.setVisible(False)
        rel_btn_layout.addWidget(self._remove_rel_btn)
        layout.addLayout(rel_btn_layout)

        layout.addStretch()

        # Buttons
        button_layout = QHBoxLayout()
        button_layout.setSpacing(8)

        self._delete_btn = self._make_button("Delete", "red_button")
        self._delete_btn.setVisible(False)
        self._delete_btn.clicked.connect(self._on_delete)
        button_layout.addWidget(self._delete_btn)

        button_layout.addStretch()

        self._cancel_btn = self._make_button("Cancel", "secondary_button")
        self._cancel_btn.clicked.connect(self.close_panel)
        button_layout.addWidget(self._cancel_btn)

        self._save_btn = self._make_button("Save", "primary_button")
        self._save_btn.clicked.connect(self._on_save)
        button_layout.addWidget(self._save_btn)

        layout.addLayout(button_layout)

        # Connect name field to clear error
        self._name_input.textChanged.connect(self._clear_name_error)

    def _make_label_font(self) -> QFont:
        font = QFont("Segoe UI", 10)
        return font

    def _make_line_edit(self) -> QLineEdit:
        le = QLineEdit()
        le.setStyleSheet(self._make_lineedit_style())
        return le

    def _make_lineedit_style(self) -> str:
        return f"""
            QLineEdit {{
                background-color: {MANTLE.name()};
                color: {TEXT.name()};
                border: 1px solid {SURFACE2.name()};
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 10px;
            }}
            QLineEdit:focus {{
                border: 1px solid {LAVENDER.name()};
            }}
        """

    def _make_textarea_style(self) -> str:
        return f"""
            QTextEdit {{
                background-color: {MANTLE.name()};
                color: {TEXT.name()};
                border: 1px solid {SURFACE2.name()};
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 10px;
            }}
            QTextEdit:focus {{
                border: 1px solid {LAVENDER.name()};
            }}
        """

    def _make_button(self, text: str, style: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setFont(QFont("Segoe UI", 10))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)

        if style == "primary_button":
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {LAVENDER.name()};
                    color: {CRUST.name()};
                    border: none;
                    border-radius: 6px;
                    padding: 6px 12px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    background-color: #c9c8ff;
                }}
            """)
        elif style == "red_button":
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: transparent;
                    color: {PINK.name()};
                    border: 1px solid {PINK.name()};
                    border-radius: 6px;
                    padding: 6px 12px;
                }}
                QPushButton:hover {{
                    background-color: {PINK.name()};
                    color: {CRUST.name()};
                }}
            """)
        elif style == "secondary_button":
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {SURFACE1.name()};
                    color: {SUBTEXT.name()};
                    border: none;
                    border-radius: 6px;
                    padding: 6px 12px;
                }}
                QPushButton:hover {{
                    background-color: {SURFACE2.name()};
                }}
            """)

        return btn

    def _make_relationship_button(self, text: str, style: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setFont(QFont("Segoe UI", 9))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)

        if style == "add_rel":
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {TEAL.name()};
                    color: {CRUST.name()};
                    border: none;
                    border-radius: 6px;
                    padding: 4px 8px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    background-color: #a8f0e8;
                }}
            """)
        elif style == "remove_rel":
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: transparent;
                    color: {PINK.name()};
                    border: 1px solid {PINK.name()};
                    border-radius: 6px;
                    padding: 4px 8px;
                }}
                QPushButton:hover {{
                    background-color: {PINK.name()};
                    color: {CRUST.name()};
                }}
            """)

        return btn

    def open_add_mode(self):
        """Clear form and set title to 'Add person'."""
        self._person_id = None
        self._title.setText("Add person")
        self._clear_form()
        self._delete_btn.setVisible(False)
        self._clear_name_error()

    def open_edit_mode(self, person_id: int, data: dict):
        """Prefill form with person data."""
        self._person_id = person_id
        self._title.setText("Edit person")
        self._name_input.setText(data.get("name", ""))
        self._surname_input.setText(data.get("surname", ""))
        self._when_born_input.setText(data.get("when_born", ""))
        self._when_died_input.setText(data.get("when_died", ""))
        self._where_born_input.setText(data.get("where_born", ""))
        self._where_died_input.setText(data.get("where_died", ""))
        self._notes_input.setPlainText(data.get("notes", ""))
        self._delete_btn.setVisible(True)
        self._clear_name_error()

        # Show relationships section
        self._rels_sep.setVisible(True)
        self._rels_label.setVisible(True)
        self._rel_list.setVisible(True)
        self._add_rel_btn.setVisible(True)
        self._remove_rel_btn.setVisible(True)

        # Populate relationships
        self._refresh_relationships(person_id)

    def close_panel(self):
        """Hide the panel."""
        self.setVisible(False)

    def _clear_form(self):
        """Clear all fields."""
        self._name_input.clear()
        self._surname_input.clear()
        self._when_born_input.clear()
        self._when_died_input.clear()
        self._where_born_input.clear()
        self._where_died_input.clear()
        self._notes_input.clear()

    def _clear_name_error(self):
        """Hide the error label."""
        self._name_error.setVisible(False)

    def _show_name_error(self, msg: str):
        """Show error below name field."""
        self._name_error.setText(msg)
        self._name_error.setVisible(True)

    def _gather_data(self) -> dict:
        """Collect all form fields into a dict."""
        return {
            "name": self._name_input.text(),
            "surname": self._surname_input.text(),
            "when_born": self._when_born_input.text(),
            "when_died": self._when_died_input.text(),
            "where_born": self._where_born_input.text(),
            "where_died": self._where_died_input.text(),
            "notes": self._notes_input.toPlainText(),
        }

    def _on_save(self):
        """Save button clicked."""
        data = self._gather_data()

        # Validate name
        if not data["name"].strip():
            self._show_name_error("Name is required")
            return

        person_id = self._person_id if self._person_id is not None else -1
        self.person_saved.emit(person_id, data)

    def _on_delete(self):
        """Delete button clicked."""
        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            "Are you sure you want to delete this person?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.person_deleted.emit(self._person_id)

    def _refresh_relationships(self, person_id: int):
        """Populate relationships list for the given person."""
        self._rel_list.clear()
        rels = self._service.get_relationships_for_person(person_id)

        for rel in rels:
            # Determine display text
            if rel["person_id"] == person_id:
                target_id = rel["related_person_id"]
                rel_type = rel["relationship_type"]
            else:
                target_id = rel["person_id"]
                rel_type = self._reverse_relationship_type(rel["relationship_type"])

            target = self._service.get_persons().get(target_id)
            if target:
                target_name = f"{target.get('surname', '')} {target.get('name', '')}".strip()
                if not target_name:
                    target_name = target.get('name', 'Unknown')
                text = f"{rel_type}  →  {target_name}"
                item = QListWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, rel["relationship_id"])
                self._rel_list.addItem(item)

    def _reverse_relationship_type(self, rel_type: str) -> str:
        """Reverse a relationship type for display."""
        mapping = {
            "parent": "child",
            "child": "parent",
            "spouse": "spouse",
            "sibling": "sibling",
            "half-sibling": "half-sibling",
            "adopted": "adopted",
        }
        return mapping.get(rel_type, rel_type)

    def _on_add_relationship(self):
        """Open relationship dialog."""
        from ui.relationship_dialog import RelationshipDialog

        source_person = self._service.get_persons().get(self._person_id)
        if not source_person:
            return

        all_persons = self._service.get_persons()
        existing = self._service.get_relationships()

        dialog = RelationshipDialog(source_person, all_persons, existing, self)
        if dialog.exec():
            result = dialog.get_result()
            if result:
                self._service.add_relationship(result)
                self.relationships_changed.emit()
                self._refresh_relationships(self._person_id)

    def _on_remove_relationship(self):
        """Remove selected relationship."""
        item = self._rel_list.currentItem()
        if not item:
            return

        rel_id = item.data(Qt.ItemDataRole.UserRole)

        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            "Remove this relationship?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._service.delete_relationship(rel_id)
            self.relationships_changed.emit()
            self._refresh_relationships(self._person_id)
