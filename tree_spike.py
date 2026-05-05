"""
Family Tree — Step 1 Spike
==========================
Goal: validate that PyQt6 can render a navigable family graph.

Hardcoded 5-node tree (3 generations):
         Аскар Жаксыбеков (0)
        /                  \
  Дина Жаксыбекова (1)   Нурлан Жаксыбеков (2)
  |
  Айгерим Сейткали (3)   Темiр Сейткали (4)

No database, no business logic, no file I/O.
"""

import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QGraphicsScene,
    QGraphicsView, QGraphicsEllipseItem, QGraphicsLineItem,
    QGraphicsTextItem, QGraphicsItem, QWidget, QVBoxLayout,
    QLabel, QStatusBar,
)
from PyQt6.QtCore import Qt, QRectF, QPointF
from PyQt6.QtGui import (
    QBrush, QColor, QPen, QFont, QPainter, QWheelEvent,
)


# ---------------------------------------------------------------------------
# Catppuccin Mocha palette
# ---------------------------------------------------------------------------
CRUST   = QColor("#11111b")
MANTLE  = QColor("#181825")
BASE    = QColor("#1e1e2e")
SURFACE0 = QColor("#313244")
SURFACE1 = QColor("#45475a")
SURFACE2 = QColor("#585b70")
OVERLAY0 = QColor("#6c7086")
TEXT    = QColor("#cdd6f4")
SUBTEXT = QColor("#a6adc8")
LAVENDER = QColor("#b4befe")
BLUE    = QColor("#89b4fa")
SAPPHIRE = QColor("#74c7ec")
TEAL    = QColor("#94e2d5")
PEACH   = QColor("#fab387")
MAUVE   = QColor("#cba6f7")
PINK    = QColor("#f38ba8")

# Node dimensions
NODE_W = 140
NODE_H = 56
NODE_RADIUS = 10          # corner radius for rounded rect (drawn manually)
H_GAP = 60               # horizontal gap between sibling nodes
V_GAP = 100              # vertical gap between generations

# ---------------------------------------------------------------------------
# Hardcoded data
# ---------------------------------------------------------------------------
PERSONS = {
    0: {"name": "Аскар",    "surname": "Жаксыбеков",  "gen": 0, "order": 0},
    1: {"name": "Дина",     "surname": "Жаксыбекова", "gen": 1, "order": 0},
    2: {"name": "Нурлан",   "surname": "Жаксыбеков",  "gen": 1, "order": 1},
    3: {"name": "Айгерим",  "surname": "Сейткали",    "gen": 2, "order": 0},
    4: {"name": "Темiр",    "surname": "Сейткали",    "gen": 2, "order": 1},
}

# (parent_id, child_id)
EDGES = [
    (0, 1),
    (0, 2),
    (1, 3),
    (1, 4),
]


def compute_positions(persons: dict) -> dict[int, QPointF]:
    """
    Simple level-based layout.
    Generation 0 is the top. Within each generation nodes are spaced by H_GAP.
    Returns {person_id: QPointF(cx, cy)} — centre of each node.
    """
    # group by generation
    by_gen: dict[int, list[int]] = {}
    for pid, p in persons.items():
        by_gen.setdefault(p["gen"], []).append(pid)

    positions: dict[int, QPointF] = {}
    for gen, ids in by_gen.items():
        ids_sorted = sorted(ids, key=lambda i: persons[i]["order"])
        total_w = len(ids_sorted) * NODE_W + (len(ids_sorted) - 1) * H_GAP
        x_start = -total_w / 2 + NODE_W / 2
        for i, pid in enumerate(ids_sorted):
            cx = x_start + i * (NODE_W + H_GAP)
            cy = gen * (NODE_H + V_GAP)
            positions[pid] = QPointF(cx, cy)
    return positions


# ---------------------------------------------------------------------------
# PersonNode — clickable QGraphicsItem
# ---------------------------------------------------------------------------
class PersonNode(QGraphicsItem):
    def __init__(self, person_id: int, data: dict, pos: QPointF):
        super().__init__()
        self.person_id = person_id
        self.data = data

        self.setPos(pos)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setAcceptHoverEvents(True)

        self._hovered = False
        self._selected_flag = False

    # -- QGraphicsItem interface ----------------------------------------

    def boundingRect(self) -> QRectF:
        return QRectF(-NODE_W / 2 - 4, -NODE_H / 2 - 4,
                      NODE_W + 8, NODE_H + 8)

    def paint(self, painter: QPainter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(-NODE_W / 2, -NODE_H / 2, NODE_W, NODE_H)

        # Background fill
        if self.isSelected():
            fill = LAVENDER
            text_color = CRUST
            border = LAVENDER
        elif self._hovered:
            fill = SURFACE1
            text_color = TEXT
            border = BLUE
        else:
            fill = SURFACE0
            text_color = TEXT
            border = SURFACE2

        painter.setBrush(QBrush(fill))
        pen = QPen(border, 2)
        painter.setPen(pen)
        painter.drawRoundedRect(rect, NODE_RADIUS, NODE_RADIUS)

        # Name text (bold)
        name_font = QFont("Segoe UI", 9, QFont.Weight.Bold)
        painter.setFont(name_font)
        painter.setPen(QPen(text_color))
        name_rect = QRectF(-NODE_W / 2 + 8, -NODE_H / 2 + 6, NODE_W - 16, 20)
        painter.drawText(name_rect, Qt.AlignmentFlag.AlignLeft, self.data["name"])

        # Surname text (regular, smaller)
        sur_font = QFont("Segoe UI", 8)
        painter.setFont(sur_font)
        painter.setPen(QPen(SUBTEXT if not self.isSelected() else CRUST))
        sur_rect = QRectF(-NODE_W / 2 + 8, -NODE_H / 2 + 26, NODE_W - 16, 18)
        painter.drawText(sur_rect, Qt.AlignmentFlag.AlignLeft, self.data["surname"])

    # -- Events ---------------------------------------------------------

    def hoverEnterEvent(self, event):
        self._hovered = True
        self.update()

    def hoverLeaveEvent(self, event):
        self._hovered = False
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            full_name = f"{self.data['name']} {self.data['surname']}"
            print(f"[click] id={self.person_id}  name='{full_name}'")
            # Notify main window via scene
            self.scene().person_clicked.emit(self.person_id, full_name)
        super().mousePressEvent(event)


# ---------------------------------------------------------------------------
# FamilyScene — QGraphicsScene with custom signal
# ---------------------------------------------------------------------------
from PyQt6.QtCore import pyqtSignal

class FamilyScene(QGraphicsScene):
    person_clicked = pyqtSignal(int, str)

    def __init__(self):
        super().__init__()
        self.setBackgroundBrush(QBrush(BASE))


# ---------------------------------------------------------------------------
# FamilyView — QGraphicsView with pan + zoom
# ---------------------------------------------------------------------------
class FamilyView(QGraphicsView):
    ZOOM_IN_FACTOR  = 1.15
    ZOOM_OUT_FACTOR = 1 / 1.15
    ZOOM_MIN = 0.2
    ZOOM_MAX = 4.0

    def __init__(self, scene: FamilyScene):
        super().__init__(scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse
        )
        self.setResizeAnchor(
            QGraphicsView.ViewportAnchor.AnchorViewCenter
        )
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFrameShape(self.Shape.NoFrame)
        self.setStyleSheet(f"background: {BASE.name()}; border: none;")
        self._zoom_level = 1.0

    def wheelEvent(self, event: QWheelEvent):
        delta = event.angleDelta().y()
        factor = self.ZOOM_IN_FACTOR if delta > 0 else self.ZOOM_OUT_FACTOR
        new_zoom = self._zoom_level * factor
        if self.ZOOM_MIN <= new_zoom <= self.ZOOM_MAX:
            self._zoom_level = new_zoom
            self.scale(factor, factor)

    def keyPressEvent(self, event):
        """Ctrl+0 resets zoom and centres the tree."""
        if event.key() == Qt.Key.Key_0 and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.resetTransform()
            self._zoom_level = 1.0
            self.fitInView(self.scene().sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
        else:
            super().keyPressEvent(event)


# ---------------------------------------------------------------------------
# Main Window
# ---------------------------------------------------------------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Family Tree — Spike v0.1")
        self.resize(900, 620)
        self.setStyleSheet(f"background-color: {MANTLE.name()};")

        # Scene
        self.scene = FamilyScene()
        self.scene.person_clicked.connect(self._on_person_clicked)

        # Build graph
        positions = compute_positions(PERSONS)
        self._build_edges(positions)
        self._build_nodes(positions)

        # View
        self.view = FamilyView(self.scene)

        # Status bar
        self.status = QStatusBar()
        self.status.setStyleSheet(
            f"background: {CRUST.name()}; color: {SUBTEXT.name()};"
            "font-size: 11px; border-top: 1px solid #313244;"
        )
        self.setStatusBar(self.status)
        self.status.showMessage(
            "Scroll — zoom  |  Drag — pan  |  Click node — inspect  |  Ctrl+0 — fit"
        )

        # Central layout
        container = QWidget()
        container.setStyleSheet(f"background: {BASE.name()};")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)
        self.setCentralWidget(container)

        # Fit tree on start
        self.scene.setSceneRect(self.scene.itemsBoundingRect().adjusted(-60, -60, 60, 60))
        self.view.fitInView(self.scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def _build_edges(self, positions: dict[int, QPointF]):
        pen = QPen(SURFACE2, 2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        for parent_id, child_id in EDGES:
            p1 = positions[parent_id]
            p2 = positions[child_id]
            # draw from bottom-centre of parent to top-centre of child
            x1, y1 = p1.x(), p1.y() + NODE_H / 2
            x2, y2 = p2.x(), p2.y() - NODE_H / 2
            line = QGraphicsLineItem(x1, y1, x2, y2)
            line.setPen(pen)
            line.setZValue(-1)   # edges behind nodes
            self.scene.addItem(line)

    def _build_nodes(self, positions: dict[int, QPointF]):
        for pid, data in PERSONS.items():
            node = PersonNode(pid, data, positions[pid])
            self.scene.addItem(node)

    def _on_person_clicked(self, person_id: int, full_name: str):
        self.status.showMessage(f"Selected: {full_name}  (id={person_id})", 4000)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
