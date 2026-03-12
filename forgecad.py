#!/usr/bin/env python3
"""
ForgeCAD - Lightweight STEP/IGES CAD Tool
KISS principle: minimal, functional, no fluff.
"""

import sys
import os
import math
import tempfile
import traceback

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QMessageBox, QSplitter,
    QGroupBox, QFormLayout, QDoubleSpinBox, QComboBox, QStatusBar,
    QTreeWidget, QTreeWidgetItem, QFrame, QScrollArea, QSizePolicy,
    QDialog, QDialogButtonBox, QSpinBox, QToolBar, QAction, QTabWidget
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QColor, QPalette, QIcon, QPixmap, QPainter

try:
    import cadquery as cq
    from cadquery import importers, exporters
    CQ_AVAILABLE = True
except ImportError:
    CQ_AVAILABLE = False

# ── VTK Viewer ──────────────────────────────────────────────────────────────
try:
    import vtk
    from vtk.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor
    VTK_AVAILABLE = True
except ImportError:
    VTK_AVAILABLE = False


# ── Palette ──────────────────────────────────────────────────────────────────
BG_DARK    = "#1a1a2e"
BG_MID     = "#16213e"
BG_PANEL   = "#0f3460"
ACCENT     = "#e94560"
ACCENT2    = "#533483"
TEXT_LIGHT = "#eaeaea"
TEXT_DIM   = "#8888aa"
BTN_HOVER  = "#e94560"

STYLE = f"""
QMainWindow, QWidget {{
    background-color: {BG_DARK};
    color: {TEXT_LIGHT};
    font-family: 'Segoe UI', 'Ubuntu', sans-serif;
    font-size: 13px;
}}
QGroupBox {{
    background-color: {BG_MID};
    border: 1px solid {BG_PANEL};
    border-radius: 6px;
    margin-top: 8px;
    padding: 6px;
    font-weight: bold;
    color: {ACCENT};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
}}
QPushButton {{
    background-color: {BG_PANEL};
    color: {TEXT_LIGHT};
    border: 1px solid {ACCENT2};
    border-radius: 5px;
    padding: 6px 14px;
    font-weight: 500;
}}
QPushButton:hover {{
    background-color: {ACCENT};
    border-color: {ACCENT};
}}
QPushButton:pressed {{
    background-color: #c73652;
}}
QPushButton:disabled {{
    color: {TEXT_DIM};
    background-color: #222244;
    border-color: #333355;
}}
QPushButton#primary {{
    background-color: {ACCENT};
    font-weight: bold;
    font-size: 13px;
}}
QPushButton#primary:hover {{
    background-color: #ff5577;
}}
QDoubleSpinBox, QSpinBox, QComboBox {{
    background-color: {BG_PANEL};
    color: {TEXT_LIGHT};
    border: 1px solid {ACCENT2};
    border-radius: 4px;
    padding: 3px 6px;
}}
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button,
QSpinBox::up-button, QSpinBox::down-button {{
    background-color: {ACCENT2};
    border-radius: 2px;
}}
QLabel {{
    color: {TEXT_LIGHT};
}}
QLabel#title {{
    color: {ACCENT};
    font-size: 22px;
    font-weight: bold;
    letter-spacing: 3px;
}}
QLabel#subtitle {{
    color: {TEXT_DIM};
    font-size: 11px;
    letter-spacing: 1px;
}}
QStatusBar {{
    background-color: {BG_PANEL};
    color: {TEXT_DIM};
    border-top: 1px solid {ACCENT2};
}}
QTreeWidget {{
    background-color: {BG_MID};
    border: 1px solid {ACCENT2};
    border-radius: 4px;
    color: {TEXT_LIGHT};
}}
QTreeWidget::item:selected {{
    background-color: {ACCENT2};
}}
QScrollBar:vertical {{
    background: {BG_MID};
    width: 8px;
}}
QScrollBar::handle:vertical {{
    background: {ACCENT2};
    border-radius: 4px;
}}
QTabWidget::pane {{
    border: 1px solid {ACCENT2};
    background: {BG_MID};
}}
QTabBar::tab {{
    background: {BG_DARK};
    color: {TEXT_DIM};
    padding: 6px 16px;
    border: 1px solid {ACCENT2};
    border-bottom: none;
    border-radius: 4px 4px 0 0;
}}
QTabBar::tab:selected {{
    background: {BG_MID};
    color: {ACCENT};
}}
"""


# ── 3D Viewer ────────────────────────────────────────────────────────────────
class Viewer3D(QWidget):
    """VTK-based 3D viewer with basic navigation."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.actor = None

        if VTK_AVAILABLE:
            self.vtkWidget = QVTKRenderWindowInteractor(self)
            self.layout.addWidget(self.vtkWidget)
            self.renderer = vtk.vtkRenderer()
            self.renderer.SetBackground(0.08, 0.08, 0.14)
            self.vtkWidget.GetRenderWindow().AddRenderer(self.renderer)
            self.interactor = self.vtkWidget.GetRenderWindow().GetInteractor()
            style = vtk.vtkInteractorStyleTrackballCamera()
            self.interactor.SetInteractorStyle(style)
            self._add_axes()
            self._add_grid()
            self.vtkWidget.Initialize()
        else:
            lbl = QLabel("VTK not available\n(install vtk to enable 3D view)")
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet(f"color: {TEXT_DIM}; font-size: 14px;")
            self.layout.addWidget(lbl)

    def _add_axes(self):
        axes = vtk.vtkAxesActor()
        axes.SetTotalLength(20, 20, 20)
        self.axes_widget = vtk.vtkOrientationMarkerWidget()
        self.axes_widget.SetOrientationMarker(axes)
        self.axes_widget.SetInteractor(self.interactor)
        self.axes_widget.SetViewport(0.0, 0.0, 0.18, 0.18)
        self.axes_widget.SetEnabled(1)
        self.axes_widget.InteractiveOff()

    def _add_grid(self):
        pts = vtk.vtkPoints()
        lines = vtk.vtkCellArray()
        size = 100
        step = 10
        idx = 0
        for i in range(-size, size + step, step):
            pts.InsertNextPoint(i, -size, 0)
            pts.InsertNextPoint(i, size, 0)
            line = vtk.vtkLine()
            line.GetPointIds().SetId(0, idx); line.GetPointIds().SetId(1, idx+1)
            lines.InsertNextCell(line); idx += 2
            pts.InsertNextPoint(-size, i, 0)
            pts.InsertNextPoint(size, i, 0)
            line = vtk.vtkLine()
            line.GetPointIds().SetId(0, idx); line.GetPointIds().SetId(1, idx+1)
            lines.InsertNextCell(line); idx += 2
        pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetLines(lines)
        mapper = vtk.vtkPolyDataMapper(); mapper.SetInputData(pd)
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(0.2, 0.2, 0.35)
        actor.GetProperty().SetLineWidth(0.5)
        self.renderer.AddActor(actor)

    def display_shape(self, shape):
        if not VTK_AVAILABLE:
            return
        if self.actor:
            self.renderer.RemoveActor(self.actor)
            self.actor = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".stl", delete=False) as f:
                tmp = f.name
            shape.val().exportStl(tmp, tolerance=0.1, angularTolerance=0.1)
            reader = vtk.vtkSTLReader()
            reader.SetFileName(tmp)
            reader.Update()
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(reader.GetOutputPort())
            self.actor = vtk.vtkActor()
            self.actor.SetMapper(mapper)
            prop = self.actor.GetProperty()
            prop.SetColor(0.2, 0.6, 0.9)
            prop.SetSpecular(0.4)
            prop.SetSpecularPower(60)
            prop.SetAmbient(0.15)
            prop.SetDiffuse(0.85)
            self.renderer.AddActor(self.actor)
            self.renderer.ResetCamera()
            self.vtkWidget.GetRenderWindow().Render()
            os.unlink(tmp)
        except Exception as e:
            print(f"Display error: {e}")

    def reset_camera(self):
        if VTK_AVAILABLE:
            self.renderer.ResetCamera()
            self.vtkWidget.GetRenderWindow().Render()

    def set_view(self, direction):
        if not VTK_AVAILABLE:
            return
        cam = self.renderer.GetActiveCamera()
        fp = cam.GetFocalPoint()
        d = 200
        views = {
            "front":  (fp[0], fp[1]-d, fp[2], 0,0,1),
            "back":   (fp[0], fp[1]+d, fp[2], 0,0,1),
            "top":    (fp[0], fp[1], fp[2]+d, 0,1,0),
            "right":  (fp[0]+d, fp[1], fp[2], 0,0,1),
            "iso":    (fp[0]+d, fp[1]-d, fp[2]+d, 0,0,1),
        }
        if direction in views:
            v = views[direction]
            cam.SetPosition(v[0], v[1], v[2])
            cam.SetViewUp(v[3], v[4], v[5])
            self.renderer.ResetCamera()
            self.vtkWidget.GetRenderWindow().Render()


# ── Operation Dialogs ────────────────────────────────────────────────────────
def make_form_dialog(title, fields):
    """Generic parameter dialog. fields = [(label, default, min, max, decimals), ...]"""
    dlg = QDialog()
    dlg.setWindowTitle(title)
    dlg.setStyleSheet(STYLE)
    dlg.setMinimumWidth(300)
    layout = QVBoxLayout(dlg)
    form = QFormLayout()
    spins = []
    for label, default, mn, mx, dec in fields:
        if dec == 0:
            spin = QSpinBox()
            spin.setRange(int(mn), int(mx))
            spin.setValue(int(default))
        else:
            spin = QDoubleSpinBox()
            spin.setRange(mn, mx)
            spin.setValue(default)
            spin.setDecimals(dec)
        form.addRow(label, spin)
        spins.append(spin)
    layout.addLayout(form)
    btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    btns.accepted.connect(dlg.accept)
    btns.rejected.connect(dlg.reject)
    layout.addWidget(btns)
    return dlg, spins


# ── Main Window ──────────────────────────────────────────────────────────────
class ForgeCAD(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ForgeCAD")
        self.resize(1280, 800)
        self.shape = None          # current cq.Workplane
        self.history = []          # list of shapes for undo
        self.current_file = None

        self._build_ui()
        self.setStyleSheet(STYLE)
        self.status("ForgeCAD ready — Open a STEP/IGES file or create a primitive")

    # ── UI Construction ──────────────────────────────────────────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(6, 6, 6, 6)
        main_layout.setSpacing(6)

        # Left panel
        left = self._build_left_panel()
        main_layout.addWidget(left, 0)

        # 3D Viewer
        self.viewer = Viewer3D()
        main_layout.addWidget(self.viewer, 1)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        self._build_toolbar()

    def _build_toolbar(self):
        tb = QToolBar("Main")
        tb.setMovable(False)
        tb.setStyleSheet(f"QToolBar {{ background: {BG_MID}; border-bottom: 1px solid {ACCENT2}; spacing: 4px; }}")
        self.addToolBar(tb)

        actions = [
            ("📂 Open", self.open_file),
            ("💾 Save", self.save_file),
            ("↩ Undo", self.undo),
            ("|", None),
            ("⊙ Front", lambda: self.viewer.set_view("front")),
            ("⊙ Top",   lambda: self.viewer.set_view("top")),
            ("⊙ Right", lambda: self.viewer.set_view("right")),
            ("⊙ Iso",   lambda: self.viewer.set_view("iso")),
            ("|", None),
            ("⟲ Reset Cam", self.viewer.reset_camera),
        ]
        for label, fn in actions:
            if label == "|":
                tb.addSeparator()
            else:
                act = QAction(label, self)
                if fn:
                    act.triggered.connect(fn)
                tb.addAction(act)

    def _build_left_panel(self):
        panel = QWidget()
        panel.setFixedWidth(260)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # Title
        title = QLabel("FORGE CAD")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignCenter)
        sub = QLabel("STEP · IGES · SOLID MODELING")
        sub.setObjectName("subtitle")
        sub.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        layout.addWidget(sub)

        # Tabs
        tabs = QTabWidget()
        tabs.addTab(self._build_primitives_tab(), "Create")
        tabs.addTab(self._build_ops_tab(), "Ops")
        tabs.addTab(self._build_transform_tab(), "Transform")
        layout.addWidget(tabs, 1)

        # File info
        self.info_label = QLabel("No file loaded")
        self.info_label.setStyleSheet(f"color: {TEXT_DIM}; font-size: 11px; padding: 4px;")
        self.info_label.setWordWrap(True)
        layout.addWidget(self.info_label)

        return panel

    def _build_primitives_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(6)

        grp = QGroupBox("Primitives")
        g = QVBoxLayout(grp)
        for label, fn in [
            ("📦 Box",      self.create_box),
            ("⬤ Cylinder", self.create_cylinder),
            ("● Sphere",   self.create_sphere),
            ("⬡ Cone",     self.create_cone),
            ("⬜ Torus",   self.create_torus),
        ]:
            btn = QPushButton(label)
            btn.clicked.connect(fn)
            g.addWidget(btn)
        lay.addWidget(grp)

        grp2 = QGroupBox("File")
        g2 = QVBoxLayout(grp2)
        for label, fn in [
            ("📂 Open STEP/IGES", self.open_file),
            ("💾 Save STEP",      self.save_file),
            ("💾 Export STL",     self.export_stl),
        ]:
            btn = QPushButton(label)
            btn.clicked.connect(fn)
            g2.addWidget(btn)
        lay.addWidget(grp2)
        lay.addStretch()
        return w

    def _build_ops_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(6)

        grp = QGroupBox("Solid Operations")
        g = QVBoxLayout(grp)
        for label, fn in [
            ("↑ Extrude",         self.op_extrude),
            ("↓ Cut Extrude",     self.op_cut_extrude),
            ("↺ Revolve",         self.op_revolve),
            ("◐ Shell",           self.op_shell),
            ("⬡ Fillet Edges",    self.op_fillet),
            ("∠ Chamfer Edges",   self.op_chamfer),
        ]:
            btn = QPushButton(label)
            btn.clicked.connect(fn)
            g.addWidget(btn)
        lay.addWidget(grp)

        grp2 = QGroupBox("Boolean")
        g2 = QVBoxLayout(grp2)
        for label, fn in [
            ("∪ Union with Box",   self.bool_union),
            ("∩ Intersect w/ Box", self.bool_intersect),
            ("− Cut with Box",     self.bool_cut),
        ]:
            btn = QPushButton(label)
            btn.clicked.connect(fn)
            g2.addWidget(btn)
        lay.addWidget(grp2)
        lay.addStretch()
        return w

    def _build_transform_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(6)

        grp = QGroupBox("Transform")
        g = QVBoxLayout(grp)
        for label, fn in [
            ("⟷ Mirror X",   lambda: self.mirror("X")),
            ("↕ Mirror Y",   lambda: self.mirror("Y")),
            ("↧ Mirror Z",   lambda: self.mirror("Z")),
            ("⟳ Rotate...",  self.rotate),
            ("⤢ Scale...",   self.scale),
            ("⤵ Translate…", self.translate),
        ]:
            btn = QPushButton(label)
            btn.clicked.connect(fn)
            g.addWidget(btn)
        lay.addWidget(grp)

        grp2 = QGroupBox("Analysis")
        g2 = QVBoxLayout(grp2)
        for label, fn in [
            ("📐 Measure Volume",    self.measure_volume),
            ("📏 Bounding Box",      self.measure_bbox),
        ]:
            btn = QPushButton(label)
            btn.clicked.connect(fn)
            g2.addWidget(btn)
        lay.addWidget(grp2)

        # Undo
        undo_btn = QPushButton("↩ Undo")
        undo_btn.setObjectName("primary")
        undo_btn.clicked.connect(self.undo)
        lay.addWidget(undo_btn)
        lay.addStretch()
        return w

    # ── Helpers ──────────────────────────────────────────────────────────────
    def status(self, msg):
        self.status_bar.showMessage(msg)

    def _push(self, shape):
        """Push current shape to history and set new shape."""
        if self.shape is not None:
            self.history.append(self.shape)
            if len(self.history) > 20:
                self.history.pop(0)
        self.shape = shape
        self.viewer.display_shape(shape)
        self._update_info()

    def _update_info(self):
        if self.shape:
            try:
                bb = self.shape.val().BoundingBox()
                txt = (f"X: {bb.xlen:.2f}  Y: {bb.ylen:.2f}  Z: {bb.zlen:.2f} mm\n"
                       f"File: {os.path.basename(self.current_file) if self.current_file else 'unsaved'}")
            except:
                txt = "Shape loaded"
            self.info_label.setText(txt)
        else:
            self.info_label.setText("No shape")

    def _require_shape(self):
        if self.shape is None:
            QMessageBox.information(self, "No Shape", "Create or open a shape first.")
            return False
        return True

    # ── File Ops ─────────────────────────────────────────────────────────────
    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open CAD File", "",
            "CAD Files (*.step *.stp *.iges *.igs);;STEP (*.step *.stp);;IGES (*.iges *.igs)"
        )
        if not path:
            return
        try:
            self.status(f"Loading {os.path.basename(path)}…")
            QApplication.processEvents()
            shape = importers.importStep(path) if path.lower().endswith((".step",".stp")) \
                    else importers.importStep(path)  # cadquery handles both
            self.current_file = path
            self._push(shape)
            self.status(f"Loaded: {os.path.basename(path)}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to open file:\n{e}")
            self.status("Open failed")

    def save_file(self):
        if not self._require_shape():
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save STEP", "", "STEP (*.step)"
        )
        if not path:
            return
        if not path.endswith(".step"):
            path += ".step"
        try:
            self.shape.val().exportStep(path)
            self.current_file = path
            self.status(f"Saved: {os.path.basename(path)}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Save failed:\n{e}")

    def export_stl(self):
        if not self._require_shape():
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export STL", "", "STL (*.stl)")
        if not path:
            return
        if not path.endswith(".stl"):
            path += ".stl"
        try:
            self.shape.val().exportStl(path, tolerance=0.05, angularTolerance=0.1)
            self.status(f"STL exported: {os.path.basename(path)}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Export failed:\n{e}")

    # ── Primitives ───────────────────────────────────────────────────────────
    def create_box(self):
        dlg, spins = make_form_dialog("Create Box", [
            ("Length (mm)", 50, 0.1, 10000, 2),
            ("Width (mm)",  50, 0.1, 10000, 2),
            ("Height (mm)", 50, 0.1, 10000, 2),
        ])
        if dlg.exec_() == QDialog.Accepted:
            l, w, h = [s.value() for s in spins]
            self._push(cq.Workplane("XY").box(l, w, h))
            self.status(f"Box {l}×{w}×{h} mm created")

    def create_cylinder(self):
        dlg, spins = make_form_dialog("Create Cylinder", [
            ("Radius (mm)", 25, 0.1, 10000, 2),
            ("Height (mm)", 50, 0.1, 10000, 2),
        ])
        if dlg.exec_() == QDialog.Accepted:
            r, h = [s.value() for s in spins]
            self._push(cq.Workplane("XY").cylinder(h, r))
            self.status(f"Cylinder r={r} h={h} mm created")

    def create_sphere(self):
        dlg, spins = make_form_dialog("Create Sphere", [
            ("Radius (mm)", 25, 0.1, 10000, 2),
        ])
        if dlg.exec_() == QDialog.Accepted:
            r = spins[0].value()
            self._push(cq.Workplane("XY").sphere(r))
            self.status(f"Sphere r={r} mm created")

    def create_cone(self):
        dlg, spins = make_form_dialog("Create Cone", [
            ("Base Radius (mm)", 25, 0.1, 10000, 2),
            ("Top Radius (mm)",   5, 0,   10000, 2),
            ("Height (mm)",      50, 0.1, 10000, 2),
        ])
        if dlg.exec_() == QDialog.Accepted:
            r1, r2, h = [s.value() for s in spins]
            s = cq.Workplane("XY").add(
                cq.Solid.makeCone(r1, r2, h)
            )
            self._push(s)
            self.status(f"Cone r1={r1} r2={r2} h={h} mm created")

    def create_torus(self):
        dlg, spins = make_form_dialog("Create Torus", [
            ("Major Radius (mm)", 40, 1, 10000, 2),
            ("Minor Radius (mm)", 10, 1, 10000, 2),
        ])
        if dlg.exec_() == QDialog.Accepted:
            R, r = [s.value() for s in spins]
            s = cq.Workplane("XY").add(
                cq.Solid.makeTorus(R, r)
            )
            self._push(s)
            self.status(f"Torus R={R} r={r} mm created")

    # ── Operations ───────────────────────────────────────────────────────────
    def op_extrude(self):
        """Extrude a rectangular pad on top face."""
        if not self._require_shape():
            return
        dlg, spins = make_form_dialog("Extrude Pad (rect on top face)", [
            ("Pad Width (mm)",  20, 0.1, 10000, 2),
            ("Pad Depth (mm)",  20, 0.1, 10000, 2),
            ("Extrude Height",  15, 0.1, 10000, 2),
        ])
        if dlg.exec_() != QDialog.Accepted:
            return
        pw, pd, ph = [s.value() for s in spins]
        try:
            result = (self.shape
                      .faces(">Z")
                      .workplane()
                      .rect(pw, pd)
                      .extrude(ph))
            self._push(result)
            self.status(f"Extruded pad {pw}×{pd}×{ph} mm on top face")
        except Exception as e:
            QMessageBox.critical(self, "Extrude Error", str(e))

    def op_cut_extrude(self):
        """Cut a circular hole through the shape along Z."""
        if not self._require_shape():
            return
        dlg, spins = make_form_dialog("Cut Extrude (circle on top face)", [
            ("Hole Radius (mm)", 10, 0.1, 10000, 2),
            ("Depth (mm)",       20, 0.1, 10000, 2),
        ])
        if dlg.exec_() != QDialog.Accepted:
            return
        r, d = [s.value() for s in spins]
        try:
            result = (self.shape
                      .faces(">Z")
                      .workplane()
                      .circle(r)
                      .cutBlind(-d))
            self._push(result)
            self.status(f"Cut hole r={r} d={d} mm")
        except Exception as e:
            QMessageBox.critical(self, "Cut Error", str(e))

    def op_revolve(self):
        """Revolve an L-profile around Z axis."""
        if not self._require_shape():
            return
        dlg, spins = make_form_dialog("Revolve (replaces shape with revolved L-profile)", [
            ("Outer Radius (mm)", 30, 1, 10000, 2),
            ("Height (mm)",       20, 1, 10000, 2),
            ("Wall Thickness",     5, 1, 10000, 2),
            ("Angle (deg)",      360, 1, 360,   1),
        ])
        if dlg.exec_() != QDialog.Accepted:
            return
        R, H, T, angle = [s.value() for s in spins]
        try:
            result = (cq.Workplane("XZ")
                      .polyline([(R-T, 0), (R, 0), (R, H), (R-T, H)])
                      .close()
                      .revolve(angle))
            self._push(result)
            self.status(f"Revolved {angle}° R={R} H={H}")
        except Exception as e:
            QMessageBox.critical(self, "Revolve Error", str(e))

    def op_shell(self):
        """Shell (hollow) the shape by removing the top face."""
        if not self._require_shape():
            return
        dlg, spins = make_form_dialog("Shell (hollow top face)", [
            ("Wall Thickness (mm)", 3, 0.1, 100, 2),
        ])
        if dlg.exec_() != QDialog.Accepted:
            return
        t = spins[0].value()
        try:
            result = self.shape.faces(">Z").shell(-t)
            self._push(result)
            self.status(f"Shelled, wall={t} mm")
        except Exception as e:
            QMessageBox.critical(self, "Shell Error", str(e))

    def op_fillet(self):
        """Fillet all edges."""
        if not self._require_shape():
            return
        dlg, spins = make_form_dialog("Fillet All Edges", [
            ("Radius (mm)", 3, 0.01, 100, 2),
        ])
        if dlg.exec_() != QDialog.Accepted:
            return
        r = spins[0].value()
        try:
            result = self.shape.edges().fillet(r)
            self._push(result)
            self.status(f"Fillet r={r} mm applied")
        except Exception as e:
            QMessageBox.critical(self, "Fillet Error", str(e))

    def op_chamfer(self):
        """Chamfer all edges."""
        if not self._require_shape():
            return
        dlg, spins = make_form_dialog("Chamfer All Edges", [
            ("Distance (mm)", 2, 0.01, 100, 2),
        ])
        if dlg.exec_() != QDialog.Accepted:
            return
        d = spins[0].value()
        try:
            result = self.shape.edges().chamfer(d)
            self._push(result)
            self.status(f"Chamfer d={d} mm applied")
        except Exception as e:
            QMessageBox.critical(self, "Chamfer Error", str(e))

    # ── Boolean ──────────────────────────────────────────────────────────────
    def _bool_tool_box(self):
        dlg, spins = make_form_dialog("Tool Box Size", [
            ("Length (mm)", 40, 0.1, 10000, 2),
            ("Width (mm)",  40, 0.1, 10000, 2),
            ("Height (mm)", 40, 0.1, 10000, 2),
            ("X offset",     0, -10000, 10000, 2),
            ("Y offset",     0, -10000, 10000, 2),
            ("Z offset",     0, -10000, 10000, 2),
        ])
        return dlg, spins

    def bool_union(self):
        if not self._require_shape():
            return
        dlg, spins = self._bool_tool_box()
        if dlg.exec_() != QDialog.Accepted:
            return
        l, w, h, ox, oy, oz = [s.value() for s in spins]
        try:
            tool = cq.Workplane("XY").box(l, w, h).translate((ox, oy, oz))
            result = self.shape.union(tool)
            self._push(result)
            self.status("Boolean union done")
        except Exception as e:
            QMessageBox.critical(self, "Union Error", str(e))

    def bool_intersect(self):
        if not self._require_shape():
            return
        dlg, spins = self._bool_tool_box()
        if dlg.exec_() != QDialog.Accepted:
            return
        l, w, h, ox, oy, oz = [s.value() for s in spins]
        try:
            tool = cq.Workplane("XY").box(l, w, h).translate((ox, oy, oz))
            result = self.shape.intersect(tool)
            self._push(result)
            self.status("Boolean intersect done")
        except Exception as e:
            QMessageBox.critical(self, "Intersect Error", str(e))

    def bool_cut(self):
        if not self._require_shape():
            return
        dlg, spins = self._bool_tool_box()
        if dlg.exec_() != QDialog.Accepted:
            return
        l, w, h, ox, oy, oz = [s.value() for s in spins]
        try:
            tool = cq.Workplane("XY").box(l, w, h).translate((ox, oy, oz))
            result = self.shape.cut(tool)
            self._push(result)
            self.status("Boolean cut done")
        except Exception as e:
            QMessageBox.critical(self, "Cut Error", str(e))

    # ── Transforms ───────────────────────────────────────────────────────────
    def mirror(self, axis):
        if not self._require_shape():
            return
        plane_map = {"X": "YZ", "Y": "XZ", "Z": "XY"}
        try:
            mirrored = self.shape.mirror(plane_map[axis])
            combined = self.shape.union(mirrored)
            self._push(combined)
            self.status(f"Mirrored about {axis}")
        except Exception as e:
            QMessageBox.critical(self, "Mirror Error", str(e))

    def rotate(self):
        if not self._require_shape():
            return
        dlg, spins = make_form_dialog("Rotate", [
            ("Axis X", 0, -1, 1, 2),
            ("Axis Y", 0, -1, 1, 2),
            ("Axis Z", 1, -1, 1, 2),
            ("Angle (deg)", 90, -360, 360, 1),
        ])
        if dlg.exec_() != QDialog.Accepted:
            return
        ax, ay, az, angle = [s.value() for s in spins]
        try:
            s = self.shape.val()
            rotated = s.rotate((0,0,0), (ax,ay,az), angle)
            self._push(cq.Workplane("XY").add(rotated))
            self.status(f"Rotated {angle}° around ({ax},{ay},{az})")
        except Exception as e:
            QMessageBox.critical(self, "Rotate Error", str(e))

    def scale(self):
        if not self._require_shape():
            return
        dlg, spins = make_form_dialog("Uniform Scale", [
            ("Scale Factor", 2.0, 0.001, 1000, 3),
        ])
        if dlg.exec_() != QDialog.Accepted:
            return
        f = spins[0].value()
        try:
            s = self.shape.val().scale(f)
            self._push(cq.Workplane("XY").add(s))
            self.status(f"Scaled ×{f}")
        except Exception as e:
            QMessageBox.critical(self, "Scale Error", str(e))

    def translate(self):
        if not self._require_shape():
            return
        dlg, spins = make_form_dialog("Translate", [
            ("X (mm)", 0, -10000, 10000, 2),
            ("Y (mm)", 0, -10000, 10000, 2),
            ("Z (mm)", 0, -10000, 10000, 2),
        ])
        if dlg.exec_() != QDialog.Accepted:
            return
        x, y, z = [s.value() for s in spins]
        try:
            s = self.shape.translate((x, y, z))
            self._push(s)
            self.status(f"Translated ({x},{y},{z}) mm")
        except Exception as e:
            QMessageBox.critical(self, "Translate Error", str(e))

    # ── Analysis ─────────────────────────────────────────────────────────────
    def measure_volume(self):
        if not self._require_shape():
            return
        try:
            vol = self.shape.val().Volume()
            QMessageBox.information(self, "Volume",
                f"Volume: {vol:.4f} mm³\n({vol/1000:.4f} cm³)")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def measure_bbox(self):
        if not self._require_shape():
            return
        try:
            bb = self.shape.val().BoundingBox()
            QMessageBox.information(self, "Bounding Box",
                f"X: {bb.xmin:.2f} → {bb.xmax:.2f}  ({bb.xlen:.2f} mm)\n"
                f"Y: {bb.ymin:.2f} → {bb.ymax:.2f}  ({bb.ylen:.2f} mm)\n"
                f"Z: {bb.zmin:.2f} → {bb.zmax:.2f}  ({bb.zlen:.2f} mm)")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    # ── Undo ─────────────────────────────────────────────────────────────────
    def undo(self):
        if not self.history:
            self.status("Nothing to undo")
            return
        self.shape = self.history.pop()
        self.viewer.display_shape(self.shape)
        self._update_info()
        self.status("Undo")


# ── Entry Point ──────────────────────────────────────────────────────────────
def main():
    if not CQ_AVAILABLE:
        print("ERROR: cadquery not installed. Run: pip install cadquery")
        sys.exit(1)
    if not VTK_AVAILABLE:
        print("WARNING: vtk not installed. 3D view disabled. Run: pip install vtk")

    app = QApplication(sys.argv)
    app.setApplicationName("ForgeCAD")
    win = ForgeCAD()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
