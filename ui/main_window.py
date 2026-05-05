"""
Main window — canvas + node editor panel, with toolbar.
"""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QToolBar, QStatusBar, QLabel
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QKeySequence, QShortcut

from ui.canvas import FamilyCanvas, CRUST, TEXT, SUBTEXT, MANTLE
from ui.node_editor import NodeEditorPanel
from logic.tree_service import TreeService


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self, tree_service: TreeService):
        super().__init__()
        self._service = tree_service

        self.setWindowTitle("Family Tree v0.1")
        self.resize(900, 620)
        self.setStyleSheet(f"background-color: {MANTLE.name()};")

        # Create canvas and panel
        self._canvas = FamilyCanvas(tree_service)
        self._panel = NodeEditorPanel(tree_service)

        # Setup central layout: canvas (stretch=1) | panel (fixed 280px, stretch=0)
        central = QWidget()
        central.setStyleSheet(f"background: {MANTLE.name()};")
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._canvas, 1)  # stretch=1
        layout.addWidget(self._panel, 0)   # stretch=0, fixed width from NodeEditorPanel

        # Add left border to panel
        self._panel.setStyleSheet(
            f"background-color: #313244; border-left: 1px solid {SUBTEXT.name()};"
        )

        self.setCentralWidget(central)

        # Setup toolbar
        self._setup_toolbar()

        # Setup status bar
        self._status = QStatusBar()
        self._status.setStyleSheet(
            f"background: {CRUST.name()}; color: {SUBTEXT.name()};"
            "font-size: 11px; border-top: 1px solid #313244;"
        )
        self.setStatusBar(self._status)
        self._status.showMessage(
            "Scroll — zoom  |  Drag — pan  |  Click node — inspect  |  Ctrl+0 — fit"
        )

        # Wire signals
        self._canvas.person_selected.connect(self._on_canvas_person_selected)
        self._panel.person_saved.connect(self._on_person_saved)
        self._panel.person_deleted.connect(self._on_person_deleted)
        self._panel.relationships_changed.connect(self._canvas.refresh)

        # Update undo button state after modifications
        self._panel.person_saved.connect(self._update_undo_button)
        self._panel.person_deleted.connect(self._update_undo_button)
        self._panel.relationships_changed.connect(self._update_undo_button)

        # Initial render
        self._canvas.refresh()
        self._update_undo_button()

    def _setup_toolbar(self):
        """Create toolbar with Undo, Add, and Fit buttons."""
        toolbar = self._add_toolbar = QToolBar("Main")
        toolbar.setMovable(False)
        toolbar.setStyleSheet(
            f"QToolBar {{ background-color: {CRUST.name()}; }}"
            f"QToolButton {{ color: {TEXT.name()}; padding: 4px 8px; }}"
        )
        self.addToolBar(toolbar)

        # Undo button
        self._undo_btn = toolbar.addAction("↩ Undo")
        self._undo_btn.triggered.connect(self._on_undo)
        self._undo_btn.setEnabled(False)
        self._undo_btn.setToolTip("Nothing to undo")

        # Keyboard shortcut for Undo
        QShortcut(QKeySequence("Ctrl+Z"), self).activated.connect(self._on_undo)

        # Add person button
        add_btn = toolbar.addAction("+ Add person")
        add_btn.triggered.connect(self._on_add_person)

        # Fit view button
        fit_btn = toolbar.addAction("Fit view")
        fit_btn.triggered.connect(self._on_fit_view)

        toolbar.addSeparator()

    def _on_add_person(self):
        """'Add person' button clicked."""
        self._panel.open_add_mode()
        self._panel.setVisible(True)

    def _on_fit_view(self):
        """'Fit view' button clicked."""
        scene_rect = self._canvas._scene.sceneRect()
        self._canvas._view.fitInView(scene_rect, Qt.AspectRatioMode.KeepAspectRatio)

    def _on_undo(self):
        """Undo button or Ctrl+Z pressed."""
        description = self._service.undo()
        if description:
            self._canvas.refresh()
            self._panel.close_panel()
            self._status.showMessage(f"Undone: {description}", 4000)
            self._update_undo_button()

    def _update_undo_button(self):
        """Update undo button state and tooltip."""
        can_undo = self._service.undo_stack.can_undo()
        self._undo_btn.setEnabled(can_undo)
        if can_undo:
            desc = self._service.undo_stack.peek_description()
            self._undo_btn.setToolTip(f"Undo: {desc}")
        else:
            self._undo_btn.setToolTip("Nothing to undo")

    def _on_canvas_person_selected(self, person_id: int):
        """Canvas emitted person_selected signal."""
        person = self._service.get_persons().get(person_id)
        if person:
            full_name = f"{person.get('name', '')} {person.get('surname', '')}".strip()
            self._status.showMessage(f"Selected: {full_name}  (id={person_id})", 4000)
            self._panel.open_edit_mode(person_id, person)
            self._panel.setVisible(True)

    def _on_person_saved(self, person_id: int, data: dict):
        """Panel emitted person_saved signal."""
        if person_id == -1:
            self._service.add_person(data)
        else:
            self._service.update_person(person_id, data)
        self._canvas.refresh()
        self._panel.close_panel()

    def _on_person_deleted(self, person_id: int):
        """Panel emitted person_deleted signal."""
        self._service.delete_person(person_id)
        self._canvas.refresh()
        self._panel.close_panel()
