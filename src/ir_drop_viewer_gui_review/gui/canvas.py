"""Map canvas: heatmap of the current view, instance outlines, grid, overlays.

Painted natively with QPainter at device-pixel resolution. Coordinates are in
micrometres; the canvas keeps a world-to-viewport transform (zoom + pan).
"""

from __future__ import annotations

from PyQt6 import QtCore, QtGui, QtWidgets

from ir_drop_viewer_gui_review.core.eval import EPS


# Signoff ramp tokens (chapter 1.1), OKLab-interpolated between stops. Here we
# sample the stops directly and interpolate in RGB for simplicity; the ramp is
# used for severity 0..2+ (clamped).
PASS_0 = QtGui.QColor("#2A3A50")
PASS_G = QtGui.QColor("#4F6B8F")
PASS_1 = QtGui.QColor("#5F7EA3")
FAIL_1 = QtGui.QColor("#E23B4F")
FAIL_15 = QtGui.QColor("#FF6E8C")
FAIL_2 = QtGui.QColor("#FFFFFF")
NA = QtGui.QColor("#9AA1AE")
CONTEXT = QtGui.QColor("#343A45")
ACCENT = QtGui.QColor("#4CC2FF")


def _lerp_color(a: QtGui.QColor, b: QtGui.QColor, t: float) -> QtGui.QColor:
    t = max(0.0, min(1.0, t))
    return QtGui.QColor(
        int(a.red() + (b.red() - a.red()) * t),
        int(a.green() + (b.green() - a.green()) * t),
        int(a.blue() + (b.blue() - a.blue()) * t),
        255,
    )


def severity_color(severity: float | None) -> QtGui.QColor:
    """Map a severity (s = value/limit) to a signoff ramp colour."""
    if severity is None:
        return NA
    if severity <= 0.9:
        t = severity / 0.9 if 0.9 > 0 else 0.0
        return _lerp_color(PASS_0, PASS_G, t)
    if severity <= 1.0:
        t = (severity - 0.9) / 0.1
        return _lerp_color(PASS_G, PASS_1, t)
    if severity <= 1.5:
        t = (severity - 1.0) / 0.5
        return _lerp_color(FAIL_1, FAIL_15, t)
    if severity <= 2.0:
        t = (severity - 1.5) / 0.5
        return _lerp_color(FAIL_15, FAIL_2, t)
    return FAIL_2


class MapCanvas(QtWidgets.QWidget):
    """The map canvas.

    Draws:
      * off-die background (bg_input) and die interior (canvas_die)
      * context silhouette for instances outside F
      * heatmap: one rect per instance, coloured by signoff severity
      * instance outlines and labels when large enough
      * accent crosshair + halo on the pinned instance
      * selection boxes (outlined in accent)
    """

    def __init__(self, state, run, parent=None):
        super().__init__(parent)
        self.state = state
        self.run = run
        self.setMouseTracking(True)
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.StrongFocus)

        # Camera: world (micrometres) -> viewport (pixels).
        self.scale = 1.0            # px per um
        self.offset = QtCore.QPointF(0, 0)  # viewport px of world (0,0)
        self.die_rect = QtCore.QRectF(0, 0, 2000, 2000)  # um, default

        # Interaction state
        self._dragging = False
        self._drag_start = QtCore.QPointF()
        self._drag_origin = QtCore.QPointF()
        self._hover_instance = None
        self._hover_point = QtCore.QPointF()
        self.evals: list = []

        # Per-instance rects in world um (computed on resize/update)
        self._instance_rects: dict[int, QtCore.QRectF] = {}
        self._instance_centers: dict[int, QtCore.QPointF] = {}

    # ---- camera -------------------------------------------------------

    def world_to_view(self, x: float, y: float) -> QtCore.QPointF:
        return QtCore.QPointF(
            self.offset.x() + x * self.scale,
            self.offset.y() + y * self.scale,
        )

    def view_to_world(self, p: QtCore.QPointF) -> QtCore.QPointF:
        return QtCore.QPointF(
            (p.x() - self.offset.x()) / self.scale,
            (p.y() - self.offset.y()) / self.scale,
        )

    def fit_to_die(self):
        if self.die_rect.isNull() or self.die_rect.isEmpty():
            return
        margin = 40
        avail_w = self.width() - 2 * margin
        avail_h = self.height() - 2 * margin
        if avail_w <= 0 or avail_h <= 0:
            return
        sx = avail_w / self.die_rect.width()
        sy = avail_h / self.die_rect.height()
        self.scale = min(sx, sy)
        cx = self.width() / 2
        cy = self.height() / 2
        dw = self.die_rect.width() * self.scale
        dh = self.die_rect.height() * self.scale
        self.offset = QtCore.QPointF(cx - dw / 2, cy - dh / 2)
        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # keep the same world point centred
        self.fit_to_die()

    # ---- data ---------------------------------------------------------

    def _recompute_instance_geometry(self):
        """Build per-instance world rects from placement + master size."""
        self._instance_rects = {}
        self._instance_centers = {}
        # Use a default cell size when LEF sizes aren't available.
        default_w = default_h = 0.6
        for inst in self.run.instances:
            x = inst.x_um if inst.x_um is not None else 0
            y = inst.y_um if inst.y_um is not None else 0
            r = QtCore.QRectF(x - default_w / 2, y - default_h / 2, default_w, default_h)
            self._instance_rects[inst.instance_id] = r
            self._instance_centers[inst.instance_id] = QtCore.QPointF(x, y)

    def set_die(self, x0, y0, x1, y1):
        self.die_rect = QtCore.QRectF(x0, y0, x1 - x0, y1 - y0)
        self.fit_to_die()

    # ---- painting -----------------------------------------------------

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, False)
        rect = event.rect()
        painter.fillRect(rect, QtGui.QColor("#101216"))  # bg_input off-die

        # die interior
        die_v = self.world_to_view(self.die_rect.x(), self.die_rect.y())
        die_size = QtCore.QSizeF(self.die_rect.width() * self.scale,
                                 self.die_rect.height() * self.scale)
        die_view = QtCore.QRectF(die_v, die_size)
        painter.fillRect(die_view, QtGui.QColor("#171A20"))  # canvas_die
        painter.setPen(QtGui.QPen(QtGui.QColor("#5A6170"), 1))
        painter.drawRect(die_view)

        if not self._instance_rects:
            self._recompute_instance_geometry()

        F = self.state.selection.F
        selected = self.state.selection.Sel
        evals = self.evals
        eval_by_instance = {e.instance_id: e for e in evals}

        # --- heatmap: one rect per instance in A ---
        A = self.state.selection.A
        for inst in self.run.instances:
            iid = inst.instance_id
            if iid not in A:
                continue
            r = self._instance_rects[iid]
            e = eval_by_instance.get(iid)
            color = severity_color(e.severity if e else None)
            vr = self._view_rect(r)
            painter.fillRect(vr, color)
            # instance outline: thin, accent if selected
            if iid in selected:
                painter.setPen(QtGui.QPen(ACCENT, 1))
            else:
                painter.setPen(QtGui.QPen(QtGui.QColor("#5A6170"), 0))
            painter.drawRect(vr)

        # --- context silhouette for instances outside F ---
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(CONTEXT)
        for inst in self.run.instances:
            iid = inst.instance_id
            if iid in F:
                continue
            vr = self._view_rect(self._instance_rects[iid])
            if vr.width() < 1 and vr.height() < 1:
                # draw as a dot
                c = self.world_to_view(
                    self._instance_centers[iid].x(),
                    self._instance_centers[iid].y(),
                )
                painter.drawRect(QtCore.QRectF(c.x() - 1, c.y() - 1, 2, 2))
            else:
                painter.drawRect(vr)

        # --- pinned crosshair + halo ---
        pinned = self.state.selection.pinned
        if pinned is not None and pinned in self._instance_centers:
            c = self._instance_centers[pinned]
            vp = self.world_to_view(c.x(), c.y())
            painter.setPen(QtGui.QPen(ACCENT, 2))
            painter.drawLine(vp.x() - 12, vp.y(), vp.x() + 12, vp.y())
            painter.drawLine(vp.x(), vp.y() - 12, vp.x(), vp.y() + 12)
            painter.setPen(QtCore.Qt.PenStyle.NoPen)
            painter.setBrush(QtGui.QBrush(ACCENT))
            painter.drawEllipse(vp, 6, 6)

        # --- hover readout marker ---
        if self._hover_instance is not None and self._hover_instance in self._instance_centers:
            c = self._instance_centers[self._hover_instance]
            vp = self.world_to_view(c.x(), c.y())
            painter.setPen(QtGui.QPen(QtGui.QColor("#A3A9B5"), 1, QtCore.Qt.PenStyle.DashLine))
            painter.drawEllipse(vp, 4, 4)

        # scale bar (bottom-right)
        self._draw_scale_bar(painter)

    def _view_rect(self, r: QtCore.QRectF) -> QtCore.QRectF:
        tl = self.world_to_view(r.x(), r.y())
        br = self.world_to_view(r.x() + r.width(), r.y() + r.height())
        return QtCore.QRectF(tl, br)

    def _draw_scale_bar(self, painter: QtGui.QPainter):
        # 100 µm bar, bottom-right corner of the die
        length_um = 100.0
        length_px = length_um * self.scale
        if length_px < 20:
            return
        margin = 8
        x = self.width() - length_px - margin
        y = self.height() - margin - 10
        painter.setPen(QtGui.QPen(QtGui.QColor("#E6E8EC"), 2))
        painter.drawLine(QtCore.QPointF(x, y), QtCore.QPointF(x + length_px, y))
        font = painter.font()
        font.setPointSize(8)
        painter.setFont(font)
        painter.setPen(QtGui.QColor("#A3A9B5"))
        painter.drawText(QtCore.QPointF(x, y - 4), "100 µm")

    # ---- interaction --------------------------------------------------

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            self._dragging = True
            self._drag_start = event.position()
            self._drag_origin = self.offset
            # pick: what's under the pointer?
            world = self.view_to_world(event.position())
            self._pick(world)
            self.setCursor(QtCore.Qt.CursorShape.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dragging:
            delta = event.position() - self._drag_start
            self.offset = QtCore.QPointF(self._drag_origin.x() + delta.x(),
                                         self._drag_origin.y() + delta.y())
            self.update()
        else:
            world = self.view_to_world(event.position())
            self._hover_point = world
            self._hover_instance = self._pick_instance(world)
            self.update()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            self._dragging = False
            self.setCursor(QtCore.Qt.CursorShape.ArrowCursor)
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        # zoom about pointer
        ang = event.angleDelta().y()
        factor = 1.25 if ang > 0 else 1 / 1.25
        before = self.view_to_world(event.position())
        self.scale *= factor
        after = self.world_to_view(before.x(), before.y())
        self.offset = QtCore.QPointF(
            self.offset.x() + (event.position().x() - after.x()),
            self.offset.y() + (event.position().y() - after.y()),
        )
        self.update()

    def _pick(self, world: QtCore.QPointF):
        # priority: pinned/selected instance under pointer, else nearest instance
        hit = self._pick_instance(world)
        if hit is not None:
            self.state.selection.pinned = hit
            self.update()

    def _pick_instance(self, world: QtCore.QPointF):
        best = None
        best_d2 = float("inf")
        for inst in self.run.instances:
            iid = inst.instance_id
            r = self._instance_rects.get(iid)
            if r is None:
                continue
            # expanded hit area for small cells
            hr = r.adjusted(-3, -3, 3, 3)
            if hr.contains(world):
                # prefer smaller (more specific) hit
                d2 = (world.x() - r.center().x()) ** 2 + (world.y() - r.center().y()) ** 2
                if d2 < best_d2:
                    best_d2 = d2
                    best = iid
        return best
