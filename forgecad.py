#!/usr/bin/env python3
"""
ForgeCAD Pro — Professional STEP/IGES CAD Workbench
Per-face selection, full op set, premium dark UI.
"""

import sys, os, math, tempfile, traceback, time
from pathlib import Path

def _check(pkg, install):
    try: __import__(pkg); return True
    except ImportError:
        print(f"[ForgeCAD] Missing: {pkg}  →  pip install {install}")
        return False

_ok = all([_check("cadquery","cadquery"), _check("vtk","vtk"), _check("PyQt5","PyQt5")])
if not _ok:
    print("\nRun: pip install cadquery vtk PyQt5")
    sys.exit(1)

import cadquery as cq
from cadquery import importers
import vtk
from vtk.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QMessageBox, QSplitter,
    QGroupBox, QFormLayout, QDoubleSpinBox, QComboBox, QStatusBar,
    QFrame, QScrollArea, QDialog, QSpinBox, QToolBar, QAction,
    QTabWidget, QTreeWidget, QTreeWidgetItem, QSlider, QTextEdit,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QDialogButtonBox, QSizePolicy
)
from PyQt5.QtCore import Qt, QTimer, QSize
from PyQt5.QtGui import QFont, QColor, QFontDatabase

# ═══════════════════════════════════════════════════════════════════════════════
#  DESIGN TOKENS
# ═══════════════════════════════════════════════════════════════════════════════
C = {
    "bg0":"#0d0e14","bg1":"#13141d","bg2":"#1a1c28","bg3":"#222438",
    "border":"#2d3050","border2":"#3d4170",
    "accent":"#00d4ff","accent2":"#0099cc","accent3":"#ff6b35",
    "green":"#00e676","red":"#ff3d71","yellow":"#ffd600",
    "text":"#e8eaf6","text2":"#8c90b8","text3":"#4a4f7a",
    "hover":"#1e2035",
}

STYLE = f"""
* {{ font-family: 'Segoe UI','Ubuntu','Helvetica Neue',sans-serif; }}
QMainWindow, QWidget {{ background:{C['bg0']}; color:{C['text']}; font-size:12px; }}
QToolBar {{ background:{C['bg1']}; border:none; border-bottom:1px solid {C['border']}; spacing:2px; padding:2px 6px; }}
QToolBar::separator {{ background:{C['border']}; width:1px; margin:4px 6px; }}
QToolButton {{ background:transparent; color:{C['text2']}; border:1px solid transparent; border-radius:5px; padding:5px 10px; font-size:11px; font-weight:500; }}
QToolButton:hover {{ background:{C['bg2']}; color:{C['accent']}; border-color:{C['border']}; }}
QToolButton:pressed {{ background:{C['bg3']}; color:{C['accent']}; border-color:{C['accent']}; }}
QGroupBox {{ background:{C['bg2']}; border:1px solid {C['border']}; border-radius:8px; margin-top:16px; padding:10px 8px 8px 8px; font-size:10px; font-weight:700; color:{C['accent']}; letter-spacing:1px; }}
QGroupBox::title {{ subcontrol-origin:margin; left:12px; padding:0 5px; background:{C['bg2']}; }}
QPushButton {{ background:{C['bg3']}; color:{C['text']}; border:1px solid {C['border2']}; border-radius:6px; padding:7px 14px; font-weight:500; font-size:12px; text-align:left; }}
QPushButton:hover {{ background:{C['bg2']}; border-color:{C['accent']}; color:{C['accent']}; }}
QPushButton:pressed {{ background:{C['accent']}; color:{C['bg0']}; border-color:{C['accent']}; }}
QPushButton:disabled {{ color:{C['text3']}; background:{C['bg1']}; border-color:{C['border']}; }}
QPushButton#accent {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {C['accent2']},stop:1 {C['accent']}); color:{C['bg0']}; border:none; font-weight:700; text-align:center; }}
QPushButton#accent:hover {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {C['accent']},stop:1 #44eeff); color:{C['bg0']}; }}
QPushButton#danger {{ border-color:{C['red']}; color:{C['red']}; }}
QPushButton#danger:hover {{ background:{C['red']}; color:white; }}
QPushButton#op {{ background:{C['bg1']}; border:1px solid {C['border']}; border-left:3px solid {C['accent3']}; border-radius:4px; padding:6px 10px; text-align:left; }}
QPushButton#op:hover {{ background:{C['bg2']}; border-left-color:{C['accent']}; color:{C['accent']}; }}
QDoubleSpinBox, QSpinBox, QComboBox {{ background:{C['bg3']}; color:{C['text']}; border:1px solid {C['border2']}; border-radius:5px; padding:4px 8px; min-height:22px; }}
QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {{ border-color:{C['accent']}; }}
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button, QSpinBox::up-button, QSpinBox::down-button {{ background:{C['border2']}; border:none; width:16px; }}
QDoubleSpinBox::up-button:hover, QSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover, QSpinBox::down-button:hover {{ background:{C['accent']}; }}
QComboBox::drop-down {{ border:none; background:{C['border2']}; width:20px; }}
QComboBox QAbstractItemView {{ background:{C['bg3']}; border:1px solid {C['accent']}; selection-background-color:{C['accent2']}; color:{C['text']}; }}
QTreeWidget, QTextEdit {{ background:{C['bg1']}; border:1px solid {C['border']}; border-radius:5px; color:{C['text']}; outline:none; }}
QTreeWidget::item {{ padding:4px 6px; border-radius:3px; }}
QTreeWidget::item:hover {{ background:{C['hover']}; }}
QTreeWidget::item:selected {{ background:{C['accent2']}; color:white; }}
QTabWidget::pane {{ border:1px solid {C['border']}; background:{C['bg1']}; border-radius:0 6px 6px 6px; }}
QTabBar::tab {{ background:{C['bg0']}; color:{C['text2']}; padding:7px 16px; border:1px solid {C['border']}; border-bottom:none; border-radius:6px 6px 0 0; font-size:11px; font-weight:600; margin-right:2px; }}
QTabBar::tab:selected {{ background:{C['bg1']}; color:{C['accent']}; border-color:{C['accent']}; }}
QTabBar::tab:hover:!selected {{ background:{C['bg2']}; color:{C['text']}; }}
QStatusBar {{ background:{C['bg1']}; color:{C['text2']}; border-top:1px solid {C['border']}; font-size:11px; padding:2px 8px; }}
QStatusBar::item {{ border:none; }}
QScrollBar:vertical {{ background:{C['bg1']}; width:7px; border-radius:3px; }}
QScrollBar::handle:vertical {{ background:{C['border2']}; border-radius:3px; min-height:20px; }}
QScrollBar::handle:vertical:hover {{ background:{C['accent']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height:0; }}
QScrollBar:horizontal {{ height:7px; background:{C['bg1']}; }}
QScrollBar::handle:horizontal {{ background:{C['border2']}; border-radius:3px; }}
QSlider::groove:horizontal {{ background:{C['bg3']}; height:4px; border-radius:2px; }}
QSlider::handle:horizontal {{ background:{C['accent']}; width:14px; height:14px; margin:-5px 0; border-radius:7px; }}
QSlider::sub-page:horizontal {{ background:{C['accent']}; border-radius:2px; }}
QTableWidget {{ background:{C['bg1']}; border:1px solid {C['border']}; gridline-color:{C['border']}; border-radius:5px; color:{C['text']}; }}
QTableWidget::item:selected {{ background:{C['accent2']}; }}
QHeaderView::section {{ background:{C['bg2']}; color:{C['text2']}; border:none; border-bottom:1px solid {C['border']}; padding:5px 8px; font-size:11px; font-weight:600; }}
QSplitter::handle {{ background:{C['border']}; }}
QSplitter::handle:horizontal {{ width:1px; }}
QSplitter::handle:vertical {{ height:1px; }}
QFrame[frameShape="4"], QFrame[frameShape="5"] {{ color:{C['border']}; }}
"""

# ═══════════════════════════════════════════════════════════════════════════════
#  PARAM DIALOG
# ═══════════════════════════════════════════════════════════════════════════════

def param_dialog(title, fields, parent=None):
    dlg = QDialog(parent)
    dlg.setWindowTitle(title)
    dlg.setMinimumWidth(340)
    dlg.setStyleSheet(STYLE + f"QDialog{{background:{C['bg1']};}} ")

    outer = QVBoxLayout(dlg)
    outer.setSpacing(0); outer.setContentsMargins(0,0,0,0)

    hdr = QWidget(); hdr.setStyleSheet(f"background:{C['bg2']};border-bottom:1px solid {C['border']};")
    hl = QVBoxLayout(hdr); hl.setContentsMargins(16,12,16,12)
    ttl = QLabel(title); ttl.setStyleSheet(f"color:{C['accent']};font-size:14px;font-weight:700;")
    hl.addWidget(ttl); outer.addWidget(hdr)

    body = QWidget(); body.setStyleSheet(f"background:{C['bg1']};")
    form = QFormLayout(body)
    form.setContentsMargins(16,16,16,16); form.setSpacing(10)
    form.setLabelAlignment(Qt.AlignRight)

    widgets = {}
    for f in fields:
        dec  = f.get("dec",2); mn=f.get("min",0); mx=f.get("max",10000)
        val  = f.get("default",0); unit=f.get("unit",""); key=f.get("key",f["label"])
        row  = QHBoxLayout()
        if dec == 0:
            w = QSpinBox(); w.setRange(int(mn),int(mx)); w.setValue(int(val))
        else:
            w = QDoubleSpinBox(); w.setRange(mn,mx); w.setDecimals(dec); w.setValue(val); w.setSingleStep(1.0)
        w.setMinimumWidth(110); row.addWidget(w)
        if unit:
            ul = QLabel(unit); ul.setStyleSheet(f"color:{C['text3']};min-width:30px;"); row.addWidget(ul)
        lbl = QLabel(f["label"]); lbl.setStyleSheet(f"color:{C['text2']};")
        form.addRow(lbl, row); widgets[key] = w
    outer.addWidget(body)

    ftr = QWidget(); ftr.setStyleSheet(f"background:{C['bg2']};border-top:1px solid {C['border']};")
    fl = QHBoxLayout(ftr); fl.setContentsMargins(16,10,16,10); fl.addStretch()
    cancel = QPushButton("Cancel"); cancel.setFixedWidth(90); cancel.clicked.connect(dlg.reject)
    ok = QPushButton("Apply"); ok.setObjectName("accent"); ok.setFixedWidth(90); ok.clicked.connect(dlg.accept)
    fl.addWidget(cancel); fl.addSpacing(8); fl.addWidget(ok)
    outer.addWidget(ftr)

    if dlg.exec_() == QDialog.Accepted:
        return True, {k: w.value() for k,w in widgets.items()}
    return False, {}


# ═══════════════════════════════════════════════════════════════════════════════
#  SELECTION INTERACTOR
# ═══════════════════════════════════════════════════════════════════════════════

class SelectionInteractor(vtk.vtkInteractorStyleTrackballCamera):
    def __init__(self, viewer):
        super().__init__()
        self.viewer = viewer
        self._press = (0,0)
        self.AddObserver("LeftButtonPressEvent",  self._press_ev)
        self.AddObserver("LeftButtonReleaseEvent",self._release_ev)

    def _press_ev(self, *_):
        self._press = self.GetInteractor().GetEventPosition()
        self.OnLeftButtonDown()

    def _release_ev(self, *_):
        pos = self.GetInteractor().GetEventPosition()
        if abs(pos[0]-self._press[0])<5 and abs(pos[1]-self._press[1])<5:
            self.viewer.pick_at(pos[0], pos[1])
        self.OnLeftButtonUp()


# ═══════════════════════════════════════════════════════════════════════════════
#  3D VIEWER  — per-face actors for real selection
# ═══════════════════════════════════════════════════════════════════════════════

class Viewer3D(QWidget):
    face_selected    = None   # set after init (pyqtSignal needs class-level)
    nothing_selected = None

    def __init__(self, on_face_sel, on_nothing_sel, parent=None):
        super().__init__(parent)
        self._on_face_sel  = on_face_sel
        self._on_nothing   = on_nothing_sel
        self._face_actors  = []   # list of (idx, actor, cq_face)
        self._sel_actor    = None
        self._sel_idx      = -1
        self._opacity      = 1.0

        lay = QVBoxLayout(self); lay.setContentsMargins(0,0,0,0)
        self.vtkWidget = QVTKRenderWindowInteractor(self)
        lay.addWidget(self.vtkWidget)

        self.ren = vtk.vtkRenderer()
        self.ren.SetBackground(0.05,0.055,0.08)
        self.ren.SetBackground2(0.08,0.09,0.13)
        self.ren.SetGradientBackground(True)
        self.rw = self.vtkWidget.GetRenderWindow()
        self.rw.AddRenderer(self.ren)
        self.rw.SetMultiSamples(4)
        self.iren = self.rw.GetInteractor()
        self._style = SelectionInteractor(self)
        self.iren.SetInteractorStyle(self._style)

        self._setup_lights()
        self._setup_grid()
        self._setup_axes()
        self.iren.Initialize()

    def _setup_lights(self):
        self.ren.RemoveAllLights()
        for pos, intensity, color in [
            ((1,1,1),     0.85, (1,1,1)),
            ((-1,-0.5,0.5),0.4, (0.8,0.9,1)),
            ((0,-1,-0.5), 0.2, (1,0.95,0.9)),
        ]:
            l = vtk.vtkLight(); l.SetPosition(*pos); l.SetFocalPoint(0,0,0)
            l.SetIntensity(intensity); l.SetColor(*color)
            l.SetLightTypeToSceneLight(); self.ren.AddLight(l)

    def _setup_grid(self):
        pts = vtk.vtkPoints(); lines = vtk.vtkCellArray()
        size,step,idx = 200,10,0
        for i in range(-size,size+step,step):
            for a,b in [((i,-size,0),(i,size,0)),((-size,i,0),(size,i,0))]:
                pts.InsertNextPoint(*a); pts.InsertNextPoint(*b)
                ln=vtk.vtkLine(); ln.GetPointIds().SetId(0,idx); ln.GetPointIds().SetId(1,idx+1)
                lines.InsertNextCell(ln); idx+=2
        pd=vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetLines(lines)
        m=vtk.vtkPolyDataMapper(); m.SetInputData(pd)
        a=vtk.vtkActor(); a.SetMapper(m)
        a.GetProperty().SetColor(0.13,0.14,0.22)
        a.GetProperty().SetLineWidth(0.8); a.GetProperty().SetOpacity(0.6)
        self.ren.AddActor(a)

    def _setup_axes(self):
        axes = vtk.vtkAxesActor(); axes.SetTotalLength(25,25,25)
        self._aw = vtk.vtkOrientationMarkerWidget()
        self._aw.SetOrientationMarker(axes)
        self._aw.SetInteractor(self.iren)
        self._aw.SetViewport(0.0,0.0,0.15,0.15)
        self._aw.SetEnabled(1); self._aw.InteractiveOff()

    # ── DISPLAY ───────────────────────────────────────────────────────────────
    def display(self, shape, reset_cam=True):
        self._clear()
        self._sel_actor=None; self._sel_idx=-1
        if shape is None: return
        try:
            solid  = shape.val()
            faces  = solid.Faces()
            self._face_actors = []

            for i, face in enumerate(faces):
                actor = self._make_face_actor(face, i)
                if actor:
                    self.ren.AddActor(actor)
                    self._face_actors.append((i, actor, face))

            self._build_edge_overlay(solid)

            if reset_cam:
                self.ren.ResetCamera()
            self.rw.Render()
        except Exception as e:
            print(f"[Viewer] display error: {e}")
            traceback.print_exc()

    def _make_face_actor(self, face, idx):
        try:
            from OCP.BRepMesh import BRepMesh_IncrementalMesh
            from OCP.StlAPI import StlAPI_Writer
            tmp = tempfile.mktemp(suffix=".stl")
            BRepMesh_IncrementalMesh(face.wrapped, 0.08, False, 0.2)
            writer = StlAPI_Writer()
            writer.Write(face.wrapped, tmp)

            reader = vtk.vtkSTLReader(); reader.SetFileName(tmp); reader.Update()
            if not os.path.exists(tmp): return None
            os.unlink(tmp)

            pd = reader.GetOutput()
            if pd.GetNumberOfPoints() == 0: return None

            normals = vtk.vtkPolyDataNormals()
            normals.SetInputData(pd)
            normals.ComputePointNormalsOn(); normals.SplittingOff(); normals.Update()

            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(normals.GetOutputPort())
            mapper.ScalarVisibilityOff()

            actor = vtk.vtkActor(); actor.SetMapper(mapper)
            p = actor.GetProperty()
            p.SetColor(0.18,0.52,0.78); p.SetSpecular(0.45); p.SetSpecularPower(80)
            p.SetAmbient(0.12); p.SetDiffuse(0.88); p.SetOpacity(self._opacity)
            actor.face_idx = idx
            return actor
        except Exception as e:
            print(f"[Viewer] face {idx} error: {e}")
            return None

    def _build_edge_overlay(self, solid):
        try:
            tmp = tempfile.mktemp(suffix=".stl")
            solid.exportStl(tmp, tolerance=0.05, angularTolerance=0.2)
            reader = vtk.vtkSTLReader(); reader.SetFileName(tmp); reader.Update()
            os.unlink(tmp)
            edges = vtk.vtkExtractEdges(); edges.SetInputData(reader.GetOutput()); edges.Update()
            m = vtk.vtkPolyDataMapper(); m.SetInputConnection(edges.GetOutputPort())
            a = vtk.vtkActor(); a.SetMapper(m)
            a.GetProperty().SetColor(0.35,0.65,0.9); a.GetProperty().SetLineWidth(0.9)
            a.GetProperty().SetOpacity(0.35)
            self.ren.AddActor(a)
        except: pass

    def _clear(self):
        for _, actor, _ in self._face_actors:
            self.ren.RemoveActor(actor)
        self._face_actors = []

    # ── PICKING ───────────────────────────────────────────────────────────────
    def pick_at(self, x, y):
        picker = vtk.vtkPropPicker()
        picker.PickProp(x, y, self.ren)
        actor = picker.GetActor()
        if actor and hasattr(actor, 'face_idx'):
            idx = actor.face_idx
            self._highlight(idx, actor)
            for i, act, face in self._face_actors:
                if i == idx:
                    self._on_face_sel(idx, face)
                    break
        else:
            self._clear_highlight()
            self._on_nothing()

    def _highlight(self, idx, actor):
        self._clear_highlight()
        self._sel_idx = idx; self._sel_actor = actor
        p = actor.GetProperty()
        p.SetColor(0.05, 0.9, 1.0); p.SetSpecular(0.9); p.SetSpecularPower(120)
        p.SetOpacity(min(1.0, self._opacity + 0.1))
        self.rw.Render()

    def _clear_highlight(self):
        if self._sel_actor:
            p = self._sel_actor.GetProperty()
            p.SetColor(0.18,0.52,0.78); p.SetSpecular(0.45); p.SetSpecularPower(80)
            p.SetOpacity(self._opacity)
            self._sel_actor=None; self._sel_idx=-1
            self.rw.Render()

    def get_sel_face(self):
        for i,_,f in self._face_actors:
            if i==self._sel_idx: return f
        return None

    # ── VIEW ──────────────────────────────────────────────────────────────────
    def set_view(self, d):
        cam = self.ren.GetActiveCamera()
        fp  = list(cam.GetFocalPoint())
        r   = 250
        p = {"front":(fp[0],fp[1]-r,fp[2],0,0,1),"back":(fp[0],fp[1]+r,fp[2],0,0,1),
             "top":(fp[0],fp[1],fp[2]+r,0,1,0),"bottom":(fp[0],fp[1],fp[2]-r,0,-1,0),
             "right":(fp[0]+r,fp[1],fp[2],0,0,1),"left":(fp[0]-r,fp[1],fp[2],0,0,1),
             "iso":(fp[0]+r*0.7,fp[1]-r*0.7,fp[2]+r*0.55,0,0,1)}
        if d in p:
            v=p[d]; cam.SetPosition(v[0],v[1],v[2]); cam.SetViewUp(v[3],v[4],v[5])
            self.ren.ResetCamera(); self.rw.Render()

    def reset_camera(self):
        self.ren.ResetCamera(); self.rw.Render()

    def set_display_mode(self, mode):
        for _,actor,_ in self._face_actors:
            p = actor.GetProperty()
            if mode=="shaded":
                p.SetRepresentationToSurface(); p.SetEdgeVisibility(False)
            elif mode=="wireframe":
                p.SetRepresentationToWireframe()
            elif mode=="shaded+edges":
                p.SetRepresentationToSurface(); p.SetEdgeVisibility(True)
                p.SetEdgeColor(0.4,0.7,1.0)
        self.rw.Render()

    def set_opacity(self, v):
        self._opacity = v
        for _,actor,_ in self._face_actors: actor.GetProperty().SetOpacity(v)
        self.rw.Render()

    def set_color(self, r, g, b):
        for _,actor,_ in self._face_actors: actor.GetProperty().SetColor(r,g,b)
        self.rw.Render()


# ═══════════════════════════════════════════════════════════════════════════════
#  MODEL TREE
# ═══════════════════════════════════════════════════════════════════════════════

class ModelTree(QTreeWidget):
    def __init__(self):
        super().__init__()
        self.setHeaderHidden(True); self.setAnimated(True)
        self.setStyleSheet(f"QTreeWidget{{background:{C['bg1']};border:none;}} QTreeWidget::item{{padding:3px 4px;}}")

    def rebuild(self, shape, fname="Untitled", history=None):
        self.clear()
        root = QTreeWidgetItem(self, [f"📦  {fname}"])
        root.setForeground(0,QColor(C['accent']))
        root.setFont(0,QFont("Segoe UI",11,QFont.Bold))
        if shape:
            solid = shape.val()
            faces = solid.Faces(); edges = solid.Edges(); verts = solid.Vertices()
            geo = QTreeWidgetItem(root,["  Geometry"])
            geo.setForeground(0,QColor(C['text2']))
            QTreeWidgetItem(geo,[f"  🔷 Faces:    {len(faces)}"])
            QTreeWidgetItem(geo,[f"  📐 Edges:    {len(edges)}"])
            QTreeWidgetItem(geo,[f"  ·  Vertices: {len(verts)}"])
            try:
                bb=solid.BoundingBox(); vol=solid.Volume()
                meas=QTreeWidgetItem(root,["  Measurements"])
                meas.setForeground(0,QColor(C['text2']))
                QTreeWidgetItem(meas,[f"  📏 {bb.xlen:.2f}×{bb.ylen:.2f}×{bb.zlen:.2f} mm"])
                QTreeWidgetItem(meas,[f"  🧊 Vol: {vol:.2f} mm³"])
                QTreeWidgetItem(meas,[f"  ⚖  Steel: {vol*7.85e-6:.4f} kg"])
            except: pass
        if history:
            ops=QTreeWidgetItem(root,[f"  History ({len(history)} steps)"])
            ops.setForeground(0,QColor(C['text2']))
            for i in range(min(6,len(history))):
                QTreeWidgetItem(ops,[f"  ↩  Step {len(history)-i}"])
        self.expandAll()


# ═══════════════════════════════════════════════════════════════════════════════
#  PROPERTIES PANEL
# ═══════════════════════════════════════════════════════════════════════════════

class PropertiesPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet(f"background:{C['bg1']};")
        lay = QVBoxLayout(self); lay.setContentsMargins(10,10,10,10); lay.setSpacing(6)
        self._title = QLabel("No selection")
        self._title.setStyleSheet(f"color:{C['accent']};font-weight:700;font-size:12px;")
        lay.addWidget(self._title)
        self._tbl = QTableWidget(0,2)
        self._tbl.horizontalHeader().hide(); self._tbl.verticalHeader().hide()
        self._tbl.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents)
        self._tbl.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch)
        self._tbl.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._tbl.setAlternatingRowColors(True)
        self._tbl.setStyleSheet(f"QTableWidget{{background:{C['bg1']};border:none;gridline-color:{C['border']};}} QTableWidget::item{{padding:3px 6px;}} QTableWidget::item:alternate{{background:{C['bg2']};}}")
        lay.addWidget(self._tbl)

    def _row(self, key, val, color=None):
        r = self._tbl.rowCount(); self._tbl.insertRow(r)
        k = QTableWidgetItem(key); k.setForeground(QColor(C['text3'])); k.setFont(QFont("Segoe UI",10,QFont.Bold))
        v = QTableWidgetItem(str(val)); v.setForeground(QColor(color or C['text']))
        self._tbl.setItem(r,0,k); self._tbl.setItem(r,1,v)

    def show_shape(self, shape):
        self._tbl.setRowCount(0); self._title.setText("Shape Properties")
        if not shape: return
        try:
            solid=shape.val(); bb=solid.BoundingBox(); vol=solid.Volume()
            faces=solid.Faces(); edges=solid.Edges()
            self._row("Faces",    str(len(faces)))
            self._row("Edges",    str(len(edges)))
            self._row("Vertices", str(len(solid.Vertices())))
            self._row("Len X",    f"{bb.xlen:.4f} mm",C['accent'])
            self._row("Len Y",    f"{bb.ylen:.4f} mm",C['accent'])
            self._row("Len Z",    f"{bb.zlen:.4f} mm",C['accent'])
            self._row("Volume",   f"{vol:.4f} mm³",   C['green'])
            self._row("Steel",    f"{vol*7.85e-6:.5f} kg",C['yellow'])
            self._row("Aluminium",f"{vol*2.70e-6:.5f} kg",C['yellow'])
        except Exception as e: self._row("Error",str(e),C['red'])

    def show_face(self, idx, face):
        self._tbl.setRowCount(0); self._title.setText(f"Face #{idx}  (selected)")
        try:
            c=face.Center(); n=face.normalAt(); a=face.Area()
            self._row("Area",    f"{a:.4f} mm²",   C['green'])
            self._row("Center X",f"{c.x:.4f} mm")
            self._row("Center Y",f"{c.y:.4f} mm")
            self._row("Center Z",f"{c.z:.4f} mm")
            self._row("Normal X",f"{n.x:.4f}")
            self._row("Normal Y",f"{n.y:.4f}")
            self._row("Normal Z",f"{n.z:.4f}")
        except Exception as e: self._row("Error",str(e),C['red'])


# ═══════════════════════════════════════════════════════════════════════════════
#  OP LOG
# ═══════════════════════════════════════════════════════════════════════════════

class OpLog(QTextEdit):
    def __init__(self):
        super().__init__(); self.setReadOnly(True); self.setMaximumHeight(110)
        self.msg("ForgeCAD Pro — ready", C['accent'])

    def msg(self, txt, color=None):
        c = color or C['text2']
        t = time.strftime("%H:%M:%S")
        self.append(f'<span style="color:{C["text3"]}">[{t}]</span> <span style="color:{c}">{txt}</span>')
        sb=self.verticalScrollBar(); sb.setValue(sb.maximum())

    def ok(self,  txt): self.msg("✓ "+txt, C['green'])
    def err(self, txt): self.msg("✗ "+txt, C['red'])
    def info(self,txt): self.msg("→ "+txt, C['text2'])


# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN WINDOW
# ═══════════════════════════════════════════════════════════════════════════════

class ForgeCADPro(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ForgeCAD Pro")
        self.resize(1440,900); self.setMinimumSize(1100,700)
        self.shape=None; self.history=[]; self.redo_stack=[]; self.current_file=None
        self._sel_face=None; self._sel_idx=-1
        self._build_ui()
        self.setStyleSheet(STYLE)
        self._update_title()
        self.log.ok("ForgeCAD Pro loaded")

    # ══════════════════════════════════════════════════════════════════════════
    def _build_ui(self):
        splitter = QSplitter(Qt.Horizontal)
        self.setCentralWidget(splitter)

        splitter.addWidget(self._build_left())

        centre = QWidget()
        cl = QVBoxLayout(centre); cl.setContentsMargins(0,0,0,0); cl.setSpacing(0)
        self.viewer = Viewer3D(self._on_face_sel, self._on_nothing_sel)
        cl.addWidget(self.viewer, 1)
        log_bar = QWidget(); log_bar.setStyleSheet(f"background:{C['bg1']};border-top:1px solid {C['border']};")
        ll = QVBoxLayout(log_bar); ll.setContentsMargins(8,4,8,4)
        self.log = OpLog(); ll.addWidget(self.log)
        cl.addWidget(log_bar)
        splitter.addWidget(centre)

        splitter.addWidget(self._build_right())
        splitter.setSizes([272,870,298]); splitter.setHandleWidth(1)

        self._build_toolbar()
        self.status_bar = QStatusBar(); self.setStatusBar(self.status_bar)
        self._st_shape = QLabel("No shape")
        self._st_shape.setStyleSheet(f"color:{C['text3']};padding:0 12px;")
        self._st_sel = QLabel("")
        self._st_sel.setStyleSheet(f"color:{C['accent']};padding:0 12px;")
        self.status_bar.addPermanentWidget(self._st_shape)
        self.status_bar.addPermanentWidget(self._st_sel)

    def _build_toolbar(self):
        tb = self.addToolBar("Main"); tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonTextOnly)

        logo = QLabel("  ⬡ FORGECAD PRO  ")
        logo.setStyleSheet(f"color:{C['accent']};font-size:13px;font-weight:800;letter-spacing:3px;padding:0 12px;border-right:1px solid {C['border']};")
        tb.addWidget(logo)

        def act(label, fn, tip="", sc=None):
            a = QAction(label, self); a.setToolTip(tip); a.triggered.connect(fn)
            if sc: a.setShortcut(sc)
            tb.addAction(a)

        act("📂 Open",  self.open_file,  "Open STEP/IGES", "Ctrl+O")
        act("💾 Save",  self.save_step,  "Save STEP",      "Ctrl+S")
        act("📤 STL",   self.export_stl, "Export STL")
        tb.addSeparator()
        act("↩ Undo",   self.undo, "Undo", "Ctrl+Z")
        act("↪ Redo",   self.redo, "Redo", "Ctrl+Y")
        tb.addSeparator()
        for lbl, view in [("⊙Front","front"),("⊙Top","top"),("⊙Right","right"),("⊙Iso","iso")]:
            a = QAction(lbl, self); a.triggered.connect(lambda _,v=view: self.viewer.set_view(v))
            tb.addAction(a)
        act("⟲ Fit", self.viewer.reset_camera, "Fit (F)", "F")
        tb.addSeparator()
        for lbl, m in [("◼ Shaded","shaded"),("◻ Wire","wireframe"),("⊟ Shd+Edge","shaded+edges")]:
            a = QAction(lbl,self); a.triggered.connect(lambda _,mode=m: self.viewer.set_display_mode(mode))
            tb.addAction(a)

    def _build_left(self):
        w = QWidget(); w.setFixedWidth(272)
        w.setStyleSheet(f"background:{C['bg1']};border-right:1px solid {C['border']};")
        lay = QVBoxLayout(w); lay.setContentsMargins(0,0,0,0); lay.setSpacing(0)

        hdr = QWidget(); hdr.setStyleSheet(f"background:{C['bg2']};border-bottom:1px solid {C['border']};")
        hl = QVBoxLayout(hdr); hl.setContentsMargins(12,8,12,8)
        t = QLabel("MODEL TREE"); t.setStyleSheet(f"color:{C['text3']};font-size:10px;font-weight:700;letter-spacing:2px;")
        hl.addWidget(t); lay.addWidget(hdr)

        self.tree = ModelTree(); lay.addWidget(self.tree, 1)

        # Quick primitives
        ph = QWidget(); ph.setStyleSheet(f"background:{C['bg2']};border-top:1px solid {C['border']};border-bottom:1px solid {C['border']};")
        phl = QHBoxLayout(ph); phl.setContentsMargins(8,5,8,5)
        pl = QLabel("NEW"); pl.setStyleSheet(f"color:{C['text3']};font-size:10px;font-weight:700;letter-spacing:2px;")
        phl.addWidget(pl); phl.addStretch(); lay.addWidget(ph)

        ps = QWidget(); ps.setStyleSheet(f"background:{C['bg1']};")
        psl = QHBoxLayout(ps); psl.setContentsMargins(6,6,6,6); psl.setSpacing(4)
        for icon, fn, tip in [
            ("□",self.create_box,"Box"),("○",self.create_cylinder,"Cylinder"),
            ("●",self.create_sphere,"Sphere"),("△",self.create_cone,"Cone"),
            ("⊕",self.create_torus,"Torus"),("⬡",self.create_wedge,"Wedge"),
        ]:
            btn = QPushButton(icon); btn.setToolTip(tip); btn.setFixedSize(36,30)
            btn.setStyleSheet(f"QPushButton{{background:{C['bg3']};color:{C['accent']};border:1px solid {C['border']};border-radius:5px;font-size:13px;}} QPushButton:hover{{background:{C['accent']};color:{C['bg0']};}}")
            btn.clicked.connect(fn); psl.addWidget(btn)
        psl.addStretch(); lay.addWidget(ps)
        return w

    def _build_right(self):
        w = QWidget(); w.setFixedWidth(292)
        w.setStyleSheet(f"background:{C['bg1']};border-left:1px solid {C['border']};")
        lay = QVBoxLayout(w); lay.setContentsMargins(0,0,0,0); lay.setSpacing(0)

        tabs = QTabWidget(); tabs.setDocumentMode(True)
        tabs.addTab(self._ops_tab(),       "Operations")
        tabs.addTab(self._transform_tab(), "Transform")
        tabs.addTab(self._view_tab(),      "View")
        lay.addWidget(tabs, 1)

        ph = QWidget(); ph.setStyleSheet(f"background:{C['bg2']};border-top:1px solid {C['border']};border-bottom:1px solid {C['border']};")
        phl = QHBoxLayout(ph); phl.setContentsMargins(12,5,12,5)
        pl = QLabel("PROPERTIES"); pl.setStyleSheet(f"color:{C['text3']};font-size:10px;font-weight:700;letter-spacing:2px;")
        phl.addWidget(pl); lay.addWidget(ph)
        self.props = PropertiesPanel(); self.props.setMaximumHeight(230)
        lay.addWidget(self.props)
        return w

    def _op_btn(self, label, fn):
        btn = QPushButton(label); btn.setObjectName("op")
        btn.clicked.connect(fn); btn.setMinimumHeight(28)
        return btn

    def _ops_tab(self):
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.NoFrame)
        w = QWidget(); lay = QVBoxLayout(w); lay.setContentsMargins(10,10,10,10); lay.setSpacing(6)

        g1 = QGroupBox("Solid Features"); v1=QVBoxLayout(g1); v1.setSpacing(3)
        for lbl,fn in [("↑ Extrude Pad",self.op_extrude),("↓ Cut Extrude",self.op_cut_extrude),
                        ("↑ Extrude on Selected Face",self.op_extrude_sel),("↓ Cut on Selected Face",self.op_cut_sel),
                        ("↺ Revolve",self.op_revolve),("↗ Loft",self.op_loft),("⋯ Sweep",self.op_sweep)]:
            v1.addWidget(self._op_btn(lbl,fn))
        lay.addWidget(g1)

        g2 = QGroupBox("Detail Features"); v2=QVBoxLayout(g2); v2.setSpacing(3)
        for lbl,fn in [("◯ Fillet All Edges",self.op_fillet),("◯ Fillet Selected Face Edges",self.op_fillet_face),
                        ("∠ Chamfer All Edges",self.op_chamfer),("∠ Chamfer Selected Face Edges",self.op_chamfer_face),
                        ("⬡ Shell (hollow)",self.op_shell)]:
            v2.addWidget(self._op_btn(lbl,fn))
        lay.addWidget(g2)

        g3 = QGroupBox("Boolean"); v3=QVBoxLayout(g3); v3.setSpacing(3)
        for lbl,fn in [("∪ Union with Box",self.bool_union),("∩ Intersect w/ Box",self.bool_intersect),
                        ("− Cut with Box",self.bool_cut)]:
            v3.addWidget(self._op_btn(lbl,fn))
        lay.addWidget(g3)

        g4 = QGroupBox("Patterns"); v4=QVBoxLayout(g4); v4.setSpacing(3)
        for lbl,fn in [("⊞ Linear Array",self.op_linear_array),("⊙ Circular Array",self.op_circular_array)]:
            v4.addWidget(self._op_btn(lbl,fn))
        lay.addWidget(g4)

        lay.addStretch(); scroll.setWidget(w); return scroll

    def _transform_tab(self):
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.NoFrame)
        w = QWidget(); lay = QVBoxLayout(w); lay.setContentsMargins(10,10,10,10); lay.setSpacing(6)

        gm = QGroupBox("Mirror"); gml=QHBoxLayout(gm); gml.setSpacing(6)
        for axis in ["X","Y","Z"]:
            btn=QPushButton(f"⟷ {axis}"); btn.clicked.connect(lambda _,a=axis: self.mirror(a)); gml.addWidget(btn)
        lay.addWidget(gm)

        gr = QGroupBox("Rotate"); grf=QFormLayout(gr); grf.setSpacing(6)
        self._rot_ax=QComboBox(); self._rot_ax.addItems(["Z","X","Y"])
        self._rot_ang=QDoubleSpinBox(); self._rot_ang.setRange(-360,360); self._rot_ang.setValue(90); self._rot_ang.setSuffix("°")
        self._rot_cx=QDoubleSpinBox(); self._rot_cx.setRange(-1e5,1e5); self._rot_cx.setSuffix(" mm")
        self._rot_cy=QDoubleSpinBox(); self._rot_cy.setRange(-1e5,1e5); self._rot_cy.setSuffix(" mm")
        self._rot_cz=QDoubleSpinBox(); self._rot_cz.setRange(-1e5,1e5); self._rot_cz.setSuffix(" mm")
        for lbl,widget in [("Axis:",self._rot_ax),("Angle:",self._rot_ang),
                             ("Center X:",self._rot_cx),("Center Y:",self._rot_cy),("Center Z:",self._rot_cz)]:
            grf.addRow(QLabel(lbl), widget)
        btn_rot=QPushButton("Apply Rotation"); btn_rot.setObjectName("accent"); btn_rot.clicked.connect(self.rotate)
        grf.addRow(btn_rot); lay.addWidget(gr)

        gs = QGroupBox("Scale"); gsf=QFormLayout(gs); gsf.setSpacing(6)
        self._scale_f=QDoubleSpinBox(); self._scale_f.setRange(0.001,10000); self._scale_f.setValue(1.0); self._scale_f.setSingleStep(0.1)
        gsf.addRow(QLabel("Factor:"),self._scale_f)
        btn_sc=QPushButton("Apply Scale"); btn_sc.setObjectName("accent"); btn_sc.clicked.connect(self.scale)
        gsf.addRow(btn_sc); lay.addWidget(gs)

        gt = QGroupBox("Translate"); gtf=QFormLayout(gt); gtf.setSpacing(6)
        self._tx=QDoubleSpinBox(); self._tx.setRange(-1e6,1e6); self._tx.setSuffix(" mm")
        self._ty=QDoubleSpinBox(); self._ty.setRange(-1e6,1e6); self._ty.setSuffix(" mm")
        self._tz=QDoubleSpinBox(); self._tz.setRange(-1e6,1e6); self._tz.setSuffix(" mm")
        for lbl,w2 in [("X:",self._tx),("Y:",self._ty),("Z:",self._tz)]: gtf.addRow(QLabel(lbl),w2)
        btn_tr=QPushButton("Apply Translation"); btn_tr.setObjectName("accent"); btn_tr.clicked.connect(self.translate)
        gtf.addRow(btn_tr); lay.addWidget(gt)

        go = QGroupBox("Align"); gol=QVBoxLayout(go); gol.setSpacing(4)
        b1=QPushButton("Center on Origin"); b1.clicked.connect(self.align_origin); gol.addWidget(b1)
        b2=QPushButton("Place on XY Plane"); b2.clicked.connect(self.place_on_xy); gol.addWidget(b2)
        lay.addWidget(go)

        lay.addStretch(); scroll.setWidget(w); return scroll

    def _view_tab(self):
        w = QWidget(); lay=QVBoxLayout(w); lay.setContentsMargins(10,10,10,10); lay.setSpacing(6)

        g1=QGroupBox("Display"); v1=QVBoxLayout(g1); v1.setSpacing(3)
        for lbl,m in [("◼ Shaded","shaded"),("◻ Wireframe","wireframe"),("⊟ Shaded + Edges","shaded+edges")]:
            btn=QPushButton(lbl); btn.clicked.connect(lambda _,mode=m: self.viewer.set_display_mode(mode))
            v1.addWidget(btn)
        lay.addWidget(g1)

        g2=QGroupBox("Transparency"); v2=QVBoxLayout(g2)
        self._opSlider=QSlider(Qt.Horizontal); self._opSlider.setRange(10,100); self._opSlider.setValue(100)
        self._opSlider.valueChanged.connect(lambda v: self.viewer.set_opacity(v/100))
        v2.addWidget(self._opSlider); lay.addWidget(g2)

        g3=QGroupBox("Material Color"); v3=QVBoxLayout(g3)
        colors=[("Steel Blue",(0.18,0.52,0.78)),("Warm Gold",(0.9,0.7,0.2)),
                ("Carbon",(0.2,0.2,0.2)),("Aluminium",(0.7,0.75,0.8)),
                ("Copper",(0.72,0.45,0.2)),("Jade",(0.2,0.7,0.5))]
        row=QHBoxLayout()
        for i,(name,rgb) in enumerate(colors):
            btn=QPushButton(); btn.setFixedSize(28,28); btn.setToolTip(name)
            r2,g2,b2=[int(x*255) for x in rgb]
            btn.setStyleSheet(f"QPushButton{{background:rgb({r2},{g2},{b2});border-radius:14px;border:2px solid {C['border']};}} QPushButton:hover{{border-color:{C['accent']};}}")
            btn.clicked.connect(lambda _,c=rgb: self.viewer.set_color(*c))
            row.addWidget(btn)
            if (i+1)%3==0: v3.addLayout(row); row=QHBoxLayout()
        if row.count(): v3.addLayout(row)
        lay.addWidget(g3)

        g4=QGroupBox("Analysis"); v4=QVBoxLayout(g4); v4.setSpacing(3)
        for lbl,fn in [("📐 Volume & Mass",self.measure_volume),("📏 Bounding Box",self.measure_bbox),
                        ("🔲 Surface Area",self.measure_surface),("📋 Export Report",self.export_report)]:
            btn=QPushButton(lbl); btn.clicked.connect(fn); v4.addWidget(btn)
        lay.addWidget(g4)

        lay.addStretch(); return w

    # ══════════════════════════════════════════════════════════════════════════
    #  HELPERS
    # ══════════════════════════════════════════════════════════════════════════

    def _update_title(self):
        fname = os.path.basename(self.current_file) if self.current_file else "Untitled"
        self.setWindowTitle(f"ForgeCAD Pro  —  {fname}")

    def _push(self, shape, desc=""):
        if self.shape is not None:
            self.history.append(self.shape)
            if len(self.history)>50: self.history.pop(0)
        self.redo_stack.clear()
        self.shape = shape
        self.viewer.display(shape)
        self.props.show_shape(shape)
        fname = os.path.basename(self.current_file) if self.current_file else "Untitled"
        self.tree.rebuild(shape, fname, self.history)
        self._update_status()
        if desc: self.log.ok(desc)

    def _update_status(self):
        if self.shape:
            try:
                bb=self.shape.val().BoundingBox()
                self._st_shape.setText(f"  {bb.xlen:.1f}×{bb.ylen:.1f}×{bb.zlen:.1f} mm")
            except: self._st_shape.setText("  Shape loaded")
        else: self._st_shape.setText("  No shape")

    def _require(self):
        if not self.shape: self.log.err("No shape — create or open one first"); return False
        return True

    def _on_face_sel(self, idx, face):
        self._sel_face=face; self._sel_idx=idx
        self.props.show_face(idx,face)
        a=face.Area(); n=face.normalAt()
        self._st_sel.setText(f"  Face {idx}  |  A={a:.2f} mm²")
        self.log.info(f"Face {idx}: area={a:.2f} mm²  n=({n.x:.2f},{n.y:.2f},{n.z:.2f})")

    def _on_nothing_sel(self):
        self._sel_face=None; self._sel_idx=-1; self._st_sel.setText("")
        if self.shape: self.props.show_shape(self.shape)

    # ── face→selector helper ───────────────────────────────────────────────────
    def _face_selector(self):
        if not self._sel_face: return ">Z"
        n=self._sel_face.normalAt()
        if abs(n.z)>=0.7: return ">Z" if n.z>0 else "<Z"
        if abs(n.x)>=0.7: return ">X" if n.x>0 else "<X"
        return ">Y" if n.y>0 else "<Y"

    # ══════════════════════════════════════════════════════════════════════════
    #  FILE
    # ══════════════════════════════════════════════════════════════════════════

    def open_file(self):
        path,_=QFileDialog.getOpenFileName(self,"Open CAD File","",
            "CAD Files (*.step *.stp *.iges *.igs);;STEP (*.step *.stp);;IGES (*.iges *.igs)")
        if not path: return
        try:
            self.log.info(f"Loading {os.path.basename(path)}…"); QApplication.processEvents()
            shape=importers.importStep(path)
            self.current_file=path; self._push(shape,f"Opened {os.path.basename(path)}")
            self._update_title()
        except Exception as e:
            self.log.err(str(e)); QMessageBox.critical(self,"Open Error",str(e))

    def save_step(self):
        if not self._require(): return
        if not self.current_file or not self.current_file.endswith((".step",".stp")):
            path,_=QFileDialog.getSaveFileName(self,"Save STEP","","STEP (*.step)")
            if not path: return
            if not path.endswith(".step"): path+=".step"
            self.current_file=path
        try:
            self.shape.val().exportStep(self.current_file)
            self.log.ok(f"Saved: {os.path.basename(self.current_file)}")
            self._update_title()
        except Exception as e: self.log.err(str(e))

    def export_stl(self):
        if not self._require(): return
        path,_=QFileDialog.getSaveFileName(self,"Export STL","","STL (*.stl)")
        if not path: return
        if not path.endswith(".stl"): path+=".stl"
        try:
            self.shape.val().exportStl(path,tolerance=0.05,angularTolerance=0.1)
            self.log.ok(f"STL: {os.path.basename(path)}")
        except Exception as e: self.log.err(str(e))

    # ══════════════════════════════════════════════════════════════════════════
    #  PRIMITIVES
    # ══════════════════════════════════════════════════════════════════════════

    def create_box(self):
        ok,v=param_dialog("Create Box",[
            {"label":"Length","key":"l","default":50,"min":0.01,"max":1e5,"unit":"mm"},
            {"label":"Width", "key":"w","default":50,"min":0.01,"max":1e5,"unit":"mm"},
            {"label":"Height","key":"h","default":30,"min":0.01,"max":1e5,"unit":"mm"},
        ],self)
        if ok: self._push(cq.Workplane("XY").box(v['l'],v['w'],v['h']),f"Box {v['l']}×{v['w']}×{v['h']}")

    def create_cylinder(self):
        ok,v=param_dialog("Create Cylinder",[
            {"label":"Radius","key":"r","default":25,"min":0.01,"max":1e5,"unit":"mm"},
            {"label":"Height","key":"h","default":60,"min":0.01,"max":1e5,"unit":"mm"},
        ],self)
        if ok: self._push(cq.Workplane("XY").cylinder(v['h'],v['r']),f"Cylinder r={v['r']} h={v['h']}")

    def create_sphere(self):
        ok,v=param_dialog("Create Sphere",[
            {"label":"Radius","key":"r","default":30,"min":0.01,"max":1e5,"unit":"mm"},
        ],self)
        if ok: self._push(cq.Workplane("XY").sphere(v['r']),f"Sphere r={v['r']}")

    def create_cone(self):
        ok,v=param_dialog("Create Cone",[
            {"label":"Base Radius","key":"r1","default":30,"min":0,"max":1e5,"unit":"mm"},
            {"label":"Top Radius", "key":"r2","default":5, "min":0,"max":1e5,"unit":"mm"},
            {"label":"Height",     "key":"h", "default":60,"min":0.01,"max":1e5,"unit":"mm"},
        ],self)
        if ok:
            self._push(cq.Workplane("XY").add(cq.Solid.makeCone(v['r1'],v['r2'],v['h'])),
                       f"Cone r1={v['r1']} r2={v['r2']} h={v['h']}")

    def create_torus(self):
        ok,v=param_dialog("Create Torus",[
            {"label":"Major Radius","key":"R","default":40,"min":1,"max":1e5,"unit":"mm"},
            {"label":"Minor Radius","key":"r","default":10,"min":0.5,"max":1e4,"unit":"mm"},
        ],self)
        if ok:
            self._push(cq.Workplane("XY").add(cq.Solid.makeTorus(v['R'],v['r'])),
                       f"Torus R={v['R']} r={v['r']}")

    def create_wedge(self):
        ok,v=param_dialog("Create Wedge",[
            {"label":"Length","key":"l","default":60,"min":0.01,"max":1e5,"unit":"mm"},
            {"label":"Width", "key":"w","default":40,"min":0.01,"max":1e5,"unit":"mm"},
            {"label":"Height","key":"h","default":30,"min":0.01,"max":1e5,"unit":"mm"},
            {"label":"Top offset X","key":"xo","default":15,"min":-1e4,"max":1e4,"unit":"mm"},
        ],self)
        if ok:
            self._push(cq.Workplane("XY").add(
                cq.Solid.makeWedge(v['l'],v['h'],v['w'],v['xo'],v['xo'],v['l']-v['xo'],v['w']-v['xo'])),
                f"Wedge {v['l']}×{v['w']}×{v['h']}")

    # ══════════════════════════════════════════════════════════════════════════
    #  OPERATIONS
    # ══════════════════════════════════════════════════════════════════════════

    def op_extrude(self):
        if not self._require(): return
        ok,v=param_dialog("Extrude Pad (rect on top face)",[
            {"label":"Width", "key":"w","default":20,"min":0.1,"max":1e5,"unit":"mm"},
            {"label":"Depth", "key":"d","default":20,"min":0.1,"max":1e5,"unit":"mm"},
            {"label":"Height","key":"h","default":15,"min":0.1,"max":1e5,"unit":"mm"},
            {"label":"X offset","key":"ox","default":0,"min":-1e4,"max":1e4,"unit":"mm"},
            {"label":"Y offset","key":"oy","default":0,"min":-1e4,"max":1e4,"unit":"mm"},
        ],self)
        if not ok: return
        try:
            r=(self.shape.faces(">Z").workplane().center(v['ox'],v['oy']).rect(v['w'],v['d']).extrude(v['h']))
            self._push(r,f"Extrude pad {v['w']}×{v['d']}×{v['h']}")
        except Exception as e: self.log.err(str(e))

    def op_cut_extrude(self):
        if not self._require(): return
        ok,v=param_dialog("Cut Extrude (circle on top face)",[
            {"label":"Radius","key":"r","default":8,"min":0.1,"max":1e5,"unit":"mm"},
            {"label":"Depth", "key":"d","default":20,"min":0.1,"max":1e5,"unit":"mm"},
            {"label":"X offset","key":"ox","default":0,"min":-1e4,"max":1e4,"unit":"mm"},
            {"label":"Y offset","key":"oy","default":0,"min":-1e4,"max":1e4,"unit":"mm"},
        ],self)
        if not ok: return
        try:
            r=(self.shape.faces(">Z").workplane().center(v['ox'],v['oy']).circle(v['r']).cutBlind(-v['d']))
            self._push(r,f"Cut hole r={v['r']} d={v['d']}")
        except Exception as e: self.log.err(str(e))

    def op_extrude_sel(self):
        if not self._require(): return
        if not self._sel_face: self.log.err("Click a face first to select it"); return
        ok,v=param_dialog("Extrude on Selected Face",[
            {"label":"Width", "key":"w","default":20,"min":0.1,"max":1e5,"unit":"mm"},
            {"label":"Depth", "key":"d","default":20,"min":0.1,"max":1e5,"unit":"mm"},
            {"label":"Height","key":"h","default":15,"min":0.1,"max":1e5,"unit":"mm"},
        ],self)
        if not ok: return
        try:
            sel=self._face_selector()
            r=self.shape.faces(sel).workplane().rect(v['w'],v['d']).extrude(v['h'])
            self._push(r,f"Extrude on face {self._sel_idx}")
        except Exception as e: self.log.err(str(e))

    def op_cut_sel(self):
        if not self._require(): return
        if not self._sel_face: self.log.err("Click a face first to select it"); return
        ok,v=param_dialog("Cut on Selected Face",[
            {"label":"Radius","key":"r","default":8,"min":0.1,"max":1e5,"unit":"mm"},
            {"label":"Depth", "key":"d","default":20,"min":0.1,"max":1e5,"unit":"mm"},
        ],self)
        if not ok: return
        try:
            sel=self._face_selector()
            r=self.shape.faces(sel).workplane().circle(v['r']).cutBlind(-v['d'])
            self._push(r,f"Cut on face {self._sel_idx}")
        except Exception as e: self.log.err(str(e))

    def op_revolve(self):
        if not self._require(): return
        ok,v=param_dialog("Revolve (L-profile)",[
            {"label":"Outer Radius","key":"R","default":30,"min":1,"max":1e5,"unit":"mm"},
            {"label":"Height",      "key":"H","default":20,"min":1,"max":1e5,"unit":"mm"},
            {"label":"Wall",        "key":"T","default":5, "min":0.1,"max":1e4,"unit":"mm"},
            {"label":"Angle",       "key":"a","default":360,"min":1,"max":360,"unit":"°"},
        ],self)
        if not ok: return
        try:
            R,H,T,a=v['R'],v['H'],v['T'],v['a']
            r=(cq.Workplane("XZ").polyline([(R-T,0),(R,0),(R,H),(R-T,H)]).close().revolve(a))
            self._push(r,f"Revolve {a}° R={R} H={H}")
        except Exception as e: self.log.err(str(e))

    def op_loft(self):
        if not self._require(): return
        ok,v=param_dialog("Loft (two rects)",[
            {"label":"Bottom W","key":"bw","default":50,"min":1,"max":1e5,"unit":"mm"},
            {"label":"Bottom D","key":"bd","default":50,"min":1,"max":1e5,"unit":"mm"},
            {"label":"Top W",   "key":"tw","default":20,"min":0,"max":1e5,"unit":"mm"},
            {"label":"Top D",   "key":"td","default":20,"min":0,"max":1e5,"unit":"mm"},
            {"label":"Height",  "key":"h", "default":40,"min":1,"max":1e5,"unit":"mm"},
        ],self)
        if not ok: return
        try:
            r=(cq.Workplane("XY").rect(v['bw'],v['bd']).workplane(offset=v['h']).rect(v['tw'],v['td']).loft())
            self._push(r,f"Loft {v['bw']}×{v['bd']} → {v['tw']}×{v['td']}")
        except Exception as e: self.log.err(str(e))

    def op_sweep(self):
        if not self._require(): return
        ok,v=param_dialog("Sweep (circle along L-path)",[
            {"label":"Profile Radius","key":"r","default":5,"min":0.1,"max":1e4,"unit":"mm"},
            {"label":"Path Length",  "key":"l","default":60,"min":1,"max":1e5,"unit":"mm"},
            {"label":"Path Rise",    "key":"h","default":30,"min":0,"max":1e5,"unit":"mm"},
        ],self)
        if not ok: return
        try:
            path=(cq.Workplane("XZ").moveTo(0,0).lineTo(v['l'],0).lineTo(v['l'],v['h']))
            r=(cq.Workplane("XY").circle(v['r']).sweep(path))
            self._push(r,f"Sweep r={v['r']}")
        except Exception as e: self.log.err(str(e))

    def op_shell(self):
        if not self._require(): return
        ok,v=param_dialog("Shell",[{"label":"Wall Thickness","key":"t","default":3,"min":0.1,"max":1e4,"unit":"mm"}],self)
        if not ok: return
        try:
            r=self.shape.faces(">Z").shell(-v['t'])
            self._push(r,f"Shell t={v['t']}")
        except Exception as e: self.log.err(str(e))

    def op_fillet(self):
        if not self._require(): return
        ok,v=param_dialog("Fillet All Edges",[{"label":"Radius","key":"r","default":3,"min":0.01,"max":1e4,"unit":"mm"}],self)
        if not ok: return
        try: self._push(self.shape.edges().fillet(v['r']),f"Fillet r={v['r']}")
        except Exception as e: self.log.err(str(e))

    def op_fillet_face(self):
        if not self._require(): return
        if not self._sel_face: self.log.err("Click a face first to select it"); return
        ok,v=param_dialog("Fillet Face Edges",[{"label":"Radius","key":"r","default":3,"min":0.01,"max":1e4,"unit":"mm"}],self)
        if not ok: return
        try:
            r=self.shape.faces(self._face_selector()).edges().fillet(v['r'])
            self._push(r,f"Fillet face {self._sel_idx} r={v['r']}")
        except Exception as e: self.log.err(str(e))

    def op_chamfer(self):
        if not self._require(): return
        ok,v=param_dialog("Chamfer All Edges",[{"label":"Distance","key":"d","default":2,"min":0.01,"max":1e4,"unit":"mm"}],self)
        if not ok: return
        try: self._push(self.shape.edges().chamfer(v['d']),f"Chamfer d={v['d']}")
        except Exception as e: self.log.err(str(e))

    def op_chamfer_face(self):
        if not self._require(): return
        if not self._sel_face: self.log.err("Click a face first to select it"); return
        ok,v=param_dialog("Chamfer Face Edges",[{"label":"Distance","key":"d","default":2,"min":0.01,"max":1e4,"unit":"mm"}],self)
        if not ok: return
        try:
            r=self.shape.faces(self._face_selector()).edges().chamfer(v['d'])
            self._push(r,f"Chamfer face {self._sel_idx} d={v['d']}")
        except Exception as e: self.log.err(str(e))

    # ── Boolean ───────────────────────────────────────────────────────────────
    def _tool_dlg(self, title):
        return param_dialog(title,[
            {"label":"Length","key":"l","default":40,"min":0.1,"max":1e5,"unit":"mm"},
            {"label":"Width", "key":"w","default":40,"min":0.1,"max":1e5,"unit":"mm"},
            {"label":"Height","key":"h","default":40,"min":0.1,"max":1e5,"unit":"mm"},
            {"label":"X off", "key":"ox","default":0,"min":-1e4,"max":1e4,"unit":"mm"},
            {"label":"Y off", "key":"oy","default":0,"min":-1e4,"max":1e4,"unit":"mm"},
            {"label":"Z off", "key":"oz","default":0,"min":-1e4,"max":1e4,"unit":"mm"},
        ],self)

    def bool_union(self):
        if not self._require(): return
        ok,v=self._tool_dlg("Union with Box")
        if not ok: return
        try:
            tool=cq.Workplane("XY").box(v['l'],v['w'],v['h']).translate((v['ox'],v['oy'],v['oz']))
            self._push(self.shape.union(tool),"Boolean union")
        except Exception as e: self.log.err(str(e))

    def bool_intersect(self):
        if not self._require(): return
        ok,v=self._tool_dlg("Intersect with Box")
        if not ok: return
        try:
            tool=cq.Workplane("XY").box(v['l'],v['w'],v['h']).translate((v['ox'],v['oy'],v['oz']))
            self._push(self.shape.intersect(tool),"Boolean intersect")
        except Exception as e: self.log.err(str(e))

    def bool_cut(self):
        if not self._require(): return
        ok,v=self._tool_dlg("Cut with Box")
        if not ok: return
        try:
            tool=cq.Workplane("XY").box(v['l'],v['w'],v['h']).translate((v['ox'],v['oy'],v['oz']))
            self._push(self.shape.cut(tool),"Boolean cut")
        except Exception as e: self.log.err(str(e))

    # ── Patterns ──────────────────────────────────────────────────────────────
    def op_linear_array(self):
        if not self._require(): return
        ok,v=param_dialog("Linear Array",[
            {"label":"Count X", "key":"nx","default":3,"min":1,"max":100,"dec":0},
            {"label":"Spacing X","key":"sx","default":30,"min":0,"max":1e5,"unit":"mm"},
            {"label":"Count Y", "key":"ny","default":1,"min":1,"max":100,"dec":0},
            {"label":"Spacing Y","key":"sy","default":30,"min":0,"max":1e5,"unit":"mm"},
        ],self)
        if not ok: return
        try:
            from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
            from OCP.gp import gp_Trsf,gp_Vec
            from OCP.TopoDS import TopoDS_Compound
            from OCP.BRep import BRep_Builder
            base=self.shape.val()
            builder=BRep_Builder(); compound=TopoDS_Compound(); builder.MakeCompound(compound)
            for ix in range(int(v['nx'])):
                for iy in range(int(v['ny'])):
                    t=gp_Trsf(); t.SetTranslation(gp_Vec(ix*v['sx'],iy*v['sy'],0))
                    moved=BRepBuilderAPI_Transform(base.wrapped,t,True).Shape()
                    builder.Add(compound,moved)
            result=cq.Workplane("XY").add(cq.Shape(compound))
            self._push(result,f"Linear array {int(v['nx'])}×{int(v['ny'])}")
        except Exception as e: self.log.err(str(e))

    def op_circular_array(self):
        if not self._require(): return
        ok,v=param_dialog("Circular Array",[
            {"label":"Count", "key":"n","default":6,"min":2,"max":360,"dec":0},
            {"label":"Radius","key":"r","default":50,"min":1,"max":1e5,"unit":"mm"},
        ],self)
        if not ok: return
        try:
            from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
            from OCP.gp import gp_Trsf,gp_Vec
            from OCP.TopoDS import TopoDS_Compound
            from OCP.BRep import BRep_Builder
            base=self.shape.val(); n=int(v['n']); R=v['r']
            builder=BRep_Builder(); compound=TopoDS_Compound(); builder.MakeCompound(compound)
            for i in range(n):
                angle=2*math.pi*i/n
                t=gp_Trsf(); t.SetTranslation(gp_Vec(R*math.cos(angle),R*math.sin(angle),0))
                moved=BRepBuilderAPI_Transform(base.wrapped,t,True).Shape()
                builder.Add(compound,moved)
            result=cq.Workplane("XY").add(cq.Shape(compound))
            self._push(result,f"Circular array n={n} R={R}")
        except Exception as e: self.log.err(str(e))

    # ══════════════════════════════════════════════════════════════════════════
    #  TRANSFORMS
    # ══════════════════════════════════════════════════════════════════════════

    def mirror(self, axis):
        if not self._require(): return
        try:
            m=self.shape.mirror({"X":"YZ","Y":"XZ","Z":"XY"}[axis])
            self._push(self.shape.union(m),f"Mirror {axis}")
        except Exception as e: self.log.err(str(e))

    def rotate(self):
        if not self._require(): return
        ax_txt=self._rot_ax.currentText(); angle=self._rot_ang.value()
        cx,cy,cz=self._rot_cx.value(),self._rot_cy.value(),self._rot_cz.value()
        ax_map={"X":(1,0,0),"Y":(0,1,0),"Z":(0,0,1)}
        ax=ax_map[ax_txt]
        try:
            s=self.shape.val()
            r=s.rotate((cx,cy,cz),(cx+ax[0],cy+ax[1],cz+ax[2]),angle)
            self._push(cq.Workplane("XY").add(r),f"Rotate {angle}° {ax_txt}")
        except Exception as e: self.log.err(str(e))

    def scale(self):
        if not self._require(): return
        f=self._scale_f.value()
        try:
            r=self.shape.val().scale(f)
            self._push(cq.Workplane("XY").add(r),f"Scale ×{f}")
        except Exception as e: self.log.err(str(e))

    def translate(self):
        if not self._require(): return
        x,y,z=self._tx.value(),self._ty.value(),self._tz.value()
        try: self._push(self.shape.translate((x,y,z)),f"Translate ({x},{y},{z})")
        except Exception as e: self.log.err(str(e))

    def align_origin(self):
        if not self._require(): return
        try:
            bb=self.shape.val().BoundingBox()
            self._push(self.shape.translate((-(bb.xmin+bb.xmax)/2,-(bb.ymin+bb.ymax)/2,-(bb.zmin+bb.zmax)/2)),"Centered on origin")
        except Exception as e: self.log.err(str(e))

    def place_on_xy(self):
        if not self._require(): return
        try:
            bb=self.shape.val().BoundingBox()
            self._push(self.shape.translate((0,0,-bb.zmin)),"Placed on XY")
        except Exception as e: self.log.err(str(e))

    # ══════════════════════════════════════════════════════════════════════════
    #  ANALYSIS
    # ══════════════════════════════════════════════════════════════════════════

    def measure_volume(self):
        if not self._require(): return
        try:
            vol=self.shape.val().Volume()
            QMessageBox.information(self,"Volume & Mass",
                f"<b>Volume:</b>  {vol:.4f} mm³  ({vol/1000:.4f} cm³)<br><br>"
                f"<b>Steel (7850 kg/m³):</b>  {vol*7.85e-6:.5f} kg<br>"
                f"<b>Aluminium (2700 kg/m³):</b>  {vol*2.7e-6:.5f} kg<br>"
                f"<b>Brass (8500 kg/m³):</b>  {vol*8.5e-6:.5f} kg")
            self.log.ok(f"Volume={vol:.2f} mm³")
        except Exception as e: self.log.err(str(e))

    def measure_bbox(self):
        if not self._require(): return
        try:
            bb=self.shape.val().BoundingBox()
            diag=math.sqrt(bb.xlen**2+bb.ylen**2+bb.zlen**2)
            QMessageBox.information(self,"Bounding Box",
                f"<b>X:</b>  {bb.xmin:.3f} → {bb.xmax:.3f}  ({bb.xlen:.3f} mm)<br>"
                f"<b>Y:</b>  {bb.ymin:.3f} → {bb.ymax:.3f}  ({bb.ylen:.3f} mm)<br>"
                f"<b>Z:</b>  {bb.zmin:.3f} → {bb.zmax:.3f}  ({bb.zlen:.3f} mm)<br>"
                f"<br><b>Diagonal:</b>  {diag:.3f} mm")
        except Exception as e: self.log.err(str(e))

    def measure_surface(self):
        if not self._require(): return
        try:
            faces=self.shape.val().Faces(); total=sum(f.Area() for f in faces)
            QMessageBox.information(self,"Surface Area",
                f"<b>Total:</b>  {total:.4f} mm²  ({total/100:.4f} cm²)<br><b>Faces:</b>  {len(faces)}")
            self.log.ok(f"Surface area={total:.2f} mm²")
        except Exception as e: self.log.err(str(e))

    def export_report(self):
        if not self._require(): return
        path,_=QFileDialog.getSaveFileName(self,"Export Report","","Text (*.txt)")
        if not path: return
        try:
            solid=self.shape.val(); bb=solid.BoundingBox(); vol=solid.Volume()
            faces=solid.Faces(); edges=solid.Edges()
            lines=["="*55,"  FORGECAD PRO — GEOMETRY REPORT","="*55,
                   f"File:     {self.current_file or 'Untitled'}",
                   f"Date:     {time.strftime('%Y-%m-%d %H:%M:%S')}","",
                   "── TOPOLOGY ──────────────────────────",
                   f"  Faces:    {len(faces)}  Edges: {len(edges)}  Verts: {len(solid.Vertices())}","",
                   "── DIMENSIONS ────────────────────────",
                   f"  X:  {bb.xlen:.4f} mm   Y:  {bb.ylen:.4f} mm   Z:  {bb.zlen:.4f} mm",
                   f"  Diagonal: {math.sqrt(bb.xlen**2+bb.ylen**2+bb.zlen**2):.4f} mm","",
                   "── MASS PROPERTIES ───────────────────",
                   f"  Volume:      {vol:.4f} mm³  /  {vol/1000:.4f} cm³",
                   f"  Surface:     {sum(f.Area() for f in faces):.4f} mm²",
                   f"  Steel mass:  {vol*7.85e-6:.5f} kg",
                   f"  Alum. mass:  {vol*2.70e-6:.5f} kg","",
                   "── FACE DETAILS ──────────────────────"]
            for i,f in enumerate(faces):
                c=f.Center(); n=f.normalAt()
                lines.append(f"  F{i:3d}  area={f.Area():10.3f} mm²  "
                             f"c=({c.x:.2f},{c.y:.2f},{c.z:.2f})  n=({n.x:.2f},{n.y:.2f},{n.z:.2f})")
            lines+=["","="*55]
            Path(path).write_text("\n".join(lines))
            self.log.ok(f"Report: {os.path.basename(path)}")
        except Exception as e: self.log.err(str(e))

    # ══════════════════════════════════════════════════════════════════════════
    #  UNDO / REDO
    # ══════════════════════════════════════════════════════════════════════════

    def undo(self):
        if not self.history: self.log.info("Nothing to undo"); return
        self.redo_stack.append(self.shape)
        self.shape=self.history.pop()
        self.viewer.display(self.shape)
        self.props.show_shape(self.shape)
        self.tree.rebuild(self.shape, os.path.basename(self.current_file) if self.current_file else "Untitled", self.history)
        self._update_status()
        self.log.info(f"Undo ({len(self.history)} remain)")

    def redo(self):
        if not self.redo_stack: self.log.info("Nothing to redo"); return
        self.history.append(self.shape)
        self.shape=self.redo_stack.pop()
        self.viewer.display(self.shape)
        self.props.show_shape(self.shape)
        self._update_status()
        self.log.info("Redo")

    def keyPressEvent(self, ev):
        if ev.key()==Qt.Key_F: self.viewer.reset_camera()
        elif ev.key()==Qt.Key_Escape: self._on_nothing_sel()
        super().keyPressEvent(ev)


# ═══════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setApplicationName("ForgeCAD Pro")
    win = ForgeCADPro()
    win.show()
    if len(sys.argv)>1 and os.path.isfile(sys.argv[1]):
        QTimer.singleShot(800, lambda: win.open_file())
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
