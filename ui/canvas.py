import sys
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QGraphicsScene, QGraphicsView,
    QGraphicsLineItem, QGraphicsItem,
)
from PyQt6.QtCore import Qt, QRectF, QPointF, pyqtSignal
from PyQt6.QtGui import (
    QBrush, QColor, QPen, QFont, QPainter, QWheelEvent,
)

from logic.tree_service import TreeService

# ---------------------------------------------------------------------------
# Catppuccin Mocha palette
# ---------------------------------------------------------------------------
CRUST    = QColor("#11111b")
MANTLE   = QColor("#181825")
BASE     = QColor("#1e1e2e")
SURFACE0 = QColor("#313244")
SURFACE1 = QColor("#45475a")
SURFACE2 = QColor("#585b70")
OVERLAY0 = QColor("#6c7086")
TEXT     = QColor("#cdd6f4")
SUBTEXT  = QColor("#a6adc8")
LAVENDER = QColor("#b4befe")
BLUE     = QColor("#89b4fa")
SAPPHIRE = QColor("#74c7ec")
TEAL     = QColor("#94e2d5")
PEACH    = QColor("#fab387")
MAUVE    = QColor("#cba6f7")
PINK     = QColor("#f38ba8")

NODE_W = 140
NODE_H = 56
NODE_RADIUS = 10
V_GAP = 100  # vertical distance between parent and children
CHILD_SPREAD_ANGLE = 60  # total angle span for children (e.g., -30° to +30°)
CHILD_DISTANCE = 180  # distance from parent to child


def compute_positions(persons: dict, relationships: list[dict]) -> dict[int, QPointF]:
    """
    Tree-based layout: children fan out from parents at specific angles.
    Root nodes (no parents) start at top center.
    """
    import math

    # Build parent→children mapping from relationships (only "parent" type)
    children_of: dict[int, list[int]] = {}
    parents_of: dict[int, int] = {}

    for rel in relationships:
        if rel.get("relationship_type") == "parent":
            parent_id = rel["person_id"]
            child_id = rel["related_person_id"]
            children_of.setdefault(parent_id, []).append(child_id)
            parents_of[child_id] = parent_id

    positions: dict[int, QPointF] = {}

    def position_subtree(person_id: int, x: float, y: float):
        """Recursively position a person and their children."""
        positions[person_id] = QPointF(x, y)

        children = children_of.get(person_id, [])
        if not children:
            return

        # Position children at angles beneath parent
        child_count = len(children)
        if child_count == 1:
            # Single child: directly below
            angle_deg = 0
            angles = [angle_deg]
        else:
            # Multiple children: spread within CHILD_SPREAD_ANGLE
            start_angle = -CHILD_SPREAD_ANGLE / 2
            angles = [
                start_angle + (CHILD_SPREAD_ANGLE / (child_count - 1)) * i
                for i in range(child_count)
            ]

        for i, child_id in enumerate(children):
            angle_deg = angles[i]
            angle_rad = math.radians(angle_deg)

            # Calculate child position
            child_x = x + CHILD_DISTANCE * math.sin(angle_rad)
            child_y = y + V_GAP

            position_subtree(child_id, child_x, child_y)

    # Find root nodes (no parents) and position from top center
    root_nodes = [pid for pid in persons.keys() if pid not in parents_of]

    # Space roots horizontally if multiple
    root_count = len(root_nodes)
    if root_count == 0:
        return positions

    if root_count == 1:
        position_subtree(root_nodes[0], 0, 0)
    else:
        # Spread roots horizontally
        root_spacing = 250
        start_x = -(root_count - 1) * root_spacing / 2
        for i, root_id in enumerate(sorted(root_nodes)):
            root_x = start_x + i * root_spacing
            position_subtree(root_id, root_x, 0)

    return positions


class PersonNode(QGraphicsItem):
    def __init__(self, person_id: int, data: dict, pos: QPointF):
        super().__init__()
        self.person_id = person_id
        self.data = data
        self.setPos(pos)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setAcceptHoverEvents(True)
        self._hovered = False

    def boundingRect(self) -> QRectF:
        return QRectF(-NODE_W / 2 - 4, -NODE_H / 2 - 4, NODE_W + 8, NODE_H + 8)

    def paint(self, painter: QPainter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(-NODE_W / 2, -NODE_H / 2, NODE_W, NODE_H)

        if self.isSelected():
            fill, text_color, border = LAVENDER, CRUST, LAVENDER
        elif self._hovered:
            fill, text_color, border = SURFACE1, TEXT, BLUE
        else:
            fill, text_color, border = SURFACE0, TEXT, SURFACE2

        painter.setBrush(QBrush(fill))
        painter.setPen(QPen(border, 2))
        painter.drawRoundedRect(rect, NODE_RADIUS, NODE_RADIUS)

        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QPen(text_color))
        painter.drawText(
            QRectF(-NODE_W / 2 + 8, -NODE_H / 2 + 6, NODE_W - 16, 20),
            Qt.AlignmentFlag.AlignLeft,
            self.data.get("name", ""),
        )

        painter.setFont(QFont("Segoe UI", 8))
        painter.setPen(QPen(SUBTEXT if not self.isSelected() else CRUST))
        painter.drawText(
            QRectF(-NODE_W / 2 + 8, -NODE_H / 2 + 26, NODE_W - 16, 18),
            Qt.AlignmentFlag.AlignLeft,
            self.data.get("surname", ""),
        )

    def hoverEnterEvent(self, event):
        self._hovered = True
        self.update()

    def hoverLeaveEvent(self, event):
        self._hovered = False
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.scene().person_clicked.emit(self.person_id)
        super().mousePressEvent(event)


class FamilyScene(QGraphicsScene):
    person_clicked = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.setBackgroundBrush(QBrush(BASE))


class FamilyView(QGraphicsView):
    ZOOM_IN_FACTOR = 1.15
    ZOOM_OUT_FACTOR = 1 / 1.15
    ZOOM_MIN = 0.2
    ZOOM_MAX = 4.0

    def __init__(self, scene: FamilyScene):
        super().__init__(scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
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
        if event.key() == Qt.Key.Key_0 and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.resetTransform()
            self._zoom_level = 1.0
            self.fitInView(self.scene().sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
        else:
            super().keyPressEvent(event)


class FamilyCanvas(QWidget):
    person_selected = pyqtSignal(int)

    def __init__(self, tree_service: TreeService, parent=None):
        super().__init__(parent)
        self._service = tree_service

        self._scene = FamilyScene()
        self._scene.person_clicked.connect(self.person_selected)
        self._view = FamilyView(self._scene)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._view)

    def refresh(self):
        self._scene.clear()
        persons = self._service.get_persons()
        relationships = self._service.get_relationships()

        positions = compute_positions(persons, relationships)

        # Render edges with deduplication
        seen = set()
        for rel in relationships:
            pid, rpid, rtype = rel["person_id"], rel["related_person_id"], rel["relationship_type"]

            # Skip if persons not in positions
            if pid not in positions or rpid not in positions:
                continue

            # Normalize type for deduplication
            norm_type = "parent" if rtype in ("parent", "child") else (
                "sibling" if rtype == "half-sibling" else rtype
            )
            canonical = frozenset({pid, rpid, norm_type})
            if canonical in seen:
                continue
            seen.add(canonical)

            # Determine pen style and direction
            if rtype == "parent":
                pen = QPen(SURFACE2, 2)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                x1, y1 = positions[pid].x(), positions[pid].y() + NODE_H / 2
                x2, y2 = positions[rpid].x(), positions[rpid].y() - NODE_H / 2
            elif rtype == "child":
                pen = QPen(SURFACE2, 2)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                x1, y1 = positions[rpid].x(), positions[rpid].y() + NODE_H / 2
                x2, y2 = positions[pid].x(), positions[pid].y() - NODE_H / 2
            elif rtype == "spouse":
                pen = QPen(PEACH, 2)
                pen.setStyle(Qt.PenStyle.DashLine)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                x1, y1 = positions[pid].x(), positions[pid].y()
                x2, y2 = positions[rpid].x(), positions[rpid].y()
            elif rtype == "sibling":
                pen = QPen(TEAL, 1)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                x1, y1 = positions[pid].x(), positions[pid].y()
                x2, y2 = positions[rpid].x(), positions[rpid].y()
            elif rtype == "half-sibling":
                pen = QPen(TEAL, 1)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                x1, y1 = positions[pid].x(), positions[pid].y()
                x2, y2 = positions[rpid].x(), positions[rpid].y()
            elif rtype == "adopted":
                pen = QPen(MAUVE, 2)
                pen.setStyle(Qt.PenStyle.DotLine)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                x1, y1 = positions[pid].x(), positions[pid].y() + NODE_H / 2
                x2, y2 = positions[rpid].x(), positions[rpid].y() - NODE_H / 2
            else:
                continue

            line = QGraphicsLineItem(x1, y1, x2, y2)
            line.setPen(pen)
            line.setZValue(-1)
            self._scene.addItem(line)

        for pid, data in persons.items():
            if pid in positions:
                self._scene.addItem(PersonNode(pid, data, positions[pid]))

        self._scene.setSceneRect(self._scene.itemsBoundingRect().adjusted(-60, -60, 60, 60))
        self._view.fitInView(self._scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
