"""brep_iz.py ciktisini gorsellestirir: dis yuzler sinifa gore renkli (fillet: R etiketi), ic yuzler soluk.
kullanim: brep_render.py parca_no cikti.png 'x,y,z/x,y,z' [...]"""
import os
import sys

import numpy as np
import trimesh
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray

from montaj import KOK

B = os.path.join(KOK, "03_cikti", "brep")
no = int(sys.argv[1])
m = trimesh.load(os.path.join(B, f"parca_{no:02d}_montajda.stl"), process=False)
yuz = np.load(os.path.join(B, f"yuz_{no:02d}.npy"))
tab = np.load(os.path.join(B, f"yuz_{no:02d}_tablo.npy"))
RENK = {0: (200, 200, 200), 1: (230, 80, 60), 2: (240, 170, 50), 3: (90, 140, 220), 4: (160, 160, 160)}
rgb = np.full((len(m.faces), 3), 245, np.uint8)
etiket = []
for i, alan, dis, sinif, R, *_ , cx, cy, cz in tab:
    s = yuz == int(i)
    if dis < 0.5:
        rgb[s] = (235, 235, 225)
        continue
    rgb[s] = RENK[int(sinif)]
    if int(sinif) == 1 and alan > 30:
        u = np.where(s)[0]
        c = m.triangles_center[u[np.argmin(np.linalg.norm(m.triangles_center[u] - [cx, cy, cz], axis=1))]]
        etiket.append((f"R{R:.0f}", c + m.face_normals[u[0]] * 0))
pts = vtk.vtkPoints()
pts.SetData(numpy_to_vtk(m.vertices.astype(np.float64), deep=True))
n = len(m.faces)
ca = vtk.vtkCellArray()
ca.ImportLegacyFormat(numpy_to_vtkIdTypeArray(np.c_[np.full(n, 3), m.faces].astype(np.int64).ravel(), deep=True))
pd = vtk.vtkPolyData()
pd.SetPoints(pts)
pd.SetPolys(ca)
pd.GetCellData().SetScalars(numpy_to_vtk(rgb, deep=True))
mp = vtk.vtkPolyDataMapper()
mp.SetInputData(pd)
mp.SetColorModeToDirectScalars()
mp.SetScalarModeToUseCellData()
a = vtk.vtkActor()
a.SetMapper(mp)
for j, g in enumerate(sys.argv[3:]):
    ren = vtk.vtkRenderer()
    ren.SetBackground(1, 1, 1)
    ren.AddActor(a)
    for t_, c in etiket:
        t = vtk.vtkBillboardTextActor3D()
        t.SetInput(t_)
        t.SetPosition(*c)
        t.GetTextProperty().SetFontSize(15)
        t.GetTextProperty().SetColor(0, 0, 0)
        t.GetTextProperty().BoldOn()
        ren.AddActor(t)
    cam = ren.GetActiveCamera()
    yon, yuk = g.split("/")
    cam.SetPosition(*[float(v) for v in yon.split(",")])
    cam.SetFocalPoint(0, 0, 0)
    cam.SetViewUp(*[float(v) for v in yuk.split(",")])
    cam.ParallelProjectionOn()
    ren.ResetCamera()
    w = vtk.vtkRenderWindow()
    w.SetOffScreenRendering(1)
    w.AddRenderer(ren)
    w.SetSize(1000, 820)
    w.Render()
    im = vtk.vtkWindowToImageFilter()
    im.SetInput(w)
    im.Update()
    y = vtk.vtkPNGWriter()
    y.SetFileName(sys.argv[2].replace(".png", f"_{j}.png"))
    y.SetInputConnection(im.GetOutputPort())
    y.Write()
