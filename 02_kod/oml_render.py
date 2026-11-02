"""Parametrik OML'in (03_cikti/oml/parametrik/ucak_oml.stl) gorsel kontrolu.

  1. genel gorunumler (golgeli)
  2. sapma haritasi: CAD yuzeyindeki her noktanin referans montaj STL'ine uzakligi (0-2 mm renk skalasi)
  3. yakin planlar: kanat koku (R10), kuyruk / dengeleyici kokleri, burun
Cikti: 03_cikti/render/parametrik/
"""
import os

import matplotlib
import numpy as np
import trimesh
import vtk
from matplotlib import cm
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray

from govde_cad import GOVDE, X_SIM
from kesitler import montaj_parcasi
from montaj import KOK

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

TASARIM = os.path.join(KOK, "03_cikti", "oml", "parametrik")
CIKTI = os.path.join(KOK, "03_cikti", "render", "parametrik")
REFERANS = GOVDE + ("kanat_ic_sag", "kanat_uc_sag", "elevon_sag", "kanat_ic_sol", "kanat_uc_sol", "elevon_sol")
SAPMA_UST = 2.0


def aktor(m, renk=None, skaler=None):
    pts = vtk.vtkPoints()
    pts.SetData(numpy_to_vtk(m.vertices.astype(np.float64), deep=True))
    n = len(m.faces)
    hucre = vtk.vtkCellArray()
    hucre.ImportLegacyFormat(numpy_to_vtkIdTypeArray(np.c_[np.full(n, 3), m.faces].astype(np.int64).ravel(), deep=True))
    pd = vtk.vtkPolyData()
    pd.SetPoints(pts)
    pd.SetPolys(hucre)
    if skaler is not None:
        rgb = (cm.turbo(np.clip(skaler / SAPMA_UST, 0, 1))[:, :3] * 255).astype(np.uint8)
        pd.GetPointData().SetScalars(numpy_to_vtk(rgb, deep=True))
    nrm = vtk.vtkPolyDataNormals()
    nrm.SetInputData(pd)
    nrm.SetFeatureAngle(40)
    mp = vtk.vtkPolyDataMapper()
    mp.SetInputConnection(nrm.GetOutputPort())
    if skaler is not None:
        mp.SetColorModeToDirectScalars()
        mp.SetScalarModeToUsePointData()
    else:
        mp.ScalarVisibilityOff()
    a = vtk.vtkActor()
    a.SetMapper(mp)
    if renk is not None:
        a.GetProperty().SetColor(*renk)
    a.GetProperty().SetAmbient(0.25)
    a.GetProperty().SetDiffuse(0.8)
    a.GetProperty().SetSpecular(0.25)
    a.GetProperty().SetSpecularPower(30)
    return a


def ciz(aktorler, cikti, yon, yukari, odak=None, olcek=None, boyut=(1200, 900), baslik=None):
    ren = vtk.vtkRenderer()
    ren.SetBackground(1, 1, 1)
    for a in aktorler:
        ren.AddActor(a)
    kam = ren.GetActiveCamera()
    kam.ParallelProjectionOn()
    kam.SetFocalPoint(0, 0, 0)
    kam.SetPosition(*yon)
    kam.SetViewUp(*yukari)
    ren.ResetCamera()
    if odak is not None:
        d = np.array(kam.GetPosition()) - np.array(kam.GetFocalPoint())
        kam.SetFocalPoint(*odak)
        kam.SetPosition(*(np.array(odak) + d))
        ren.ResetCameraClippingRange()
    if olcek is not None:
        kam.SetParallelScale(olcek)
    else:
        kam.Zoom(1.9)
    if baslik:
        t = vtk.vtkTextActor()
        t.SetInput(baslik)
        t.GetTextProperty().SetFontSize(20)
        t.GetTextProperty().SetColor(0, 0, 0)
        t.SetPosition(15, boyut[1] - 35)
        ren.AddViewProp(t)
    w = vtk.vtkRenderWindow()
    w.SetOffScreenRendering(1)
    w.AddRenderer(ren)
    w.SetSize(*boyut)
    w.Render()
    im = vtk.vtkWindowToImageFilter()
    im.SetInput(w)
    im.Update()
    y = vtk.vtkPNGWriter()
    y.SetFileName(os.path.join(CIKTI, cikti))
    y.SetInputConnection(im.GetOutputPort())
    y.Write()


GORUNUM = {
    "iso_on": ((-1, 0.8, 1.3), (0, 1, 0)),
    "iso_arka": ((1, 0.6, -1.3), (0, 1, 0)),
    "iso_alt": ((-0.8, -1, 0.9), (0, 1, 0)),
    "ust": ((0, 1, 0), (0, 0, 1)),
    "yan": ((-1, 0, 0), (0, 1, 0)),
    "on": ((0, 0, 1), (0, 1, 0)),
}


if __name__ == "__main__":
    os.makedirs(CIKTI, exist_ok=True)
    cad = trimesh.load(os.path.join(TASARIM, "ucak_oml.stl"))
    ref = trimesh.util.concatenate([montaj_parcasi(a) for a in REFERANS])
    _, d, _ = trimesh.proximity.closest_point(ref, cad.vertices)
    np.save(os.path.join(CIKTI, "sapma.npy"), d)
    print(f"CAD -> STL sapmasi ({len(d)} kose): medyan {np.median(d):.2f}, %90 {np.percentile(d, 90):.2f}, "
          f"%99 {np.percentile(d, 99):.2f}, en buyuk {d.max():.2f} mm")

    gri = aktor(cad, renk=(0.70, 0.76, 0.84))
    renkli = aktor(cad, skaler=d)
    for ad, (yon, yuk) in GORUNUM.items():
        ciz([gri], f"genel_{ad}.png", yon, yuk, baslik=f"tasarim OML - {ad}")
        ciz([renkli], f"sapma_{ad}.png", yon, yuk, baslik=f"CAD -> STL sapmasi (0-{SAPMA_UST:.0f} mm) - {ad}")

    # yakin planlar (govde cercevesi: burun +z, ust +y, sag kanat -x)
    yakin = {
        "kanat_koku_ust": ((-0.7, 1, 0.9), (0, 1, 0), (705, 130, 20), 110),
        "kanat_koku_alt": ((-0.7, -1, 0.9), (0, 1, 0), (705, 105, 20), 110),
        "kuyruk_iso": ((-1, 0.5, -1), (0, 1, 0), (742, 130, -100), 95),
        "kuyruk_yan": ((-1, 0, 0), (0, 1, 0), (742, 140, -80), 110),
        "kuyruk_alt": ((-0.8, -0.6, -0.6), (0, 1, 0), (742, 85, -80), 80),
        "burun": ((-1, 0.4, 1), (0, 1, 0), (742, 125, 300), 75),
    }
    for ad, (yon, yuk, odak, olcek) in yakin.items():
        ciz([gri], f"yakin_{ad}.png", yon, yuk, odak, olcek, baslik=ad)
        ciz([renkli], f"yakin_{ad}_sapma.png", yon, yuk, odak, olcek, baslik=f"{ad} - sapma 0-{SAPMA_UST:.0f} mm")

    fig, ax = plt.subplots(figsize=(6, 0.8))
    fig.colorbar(cm.ScalarMappable(norm=matplotlib.colors.Normalize(0, SAPMA_UST), cmap="turbo"), cax=ax,
                 orientation="horizontal", label="CAD -> referans STL uzakligi [mm]")
    fig.savefig(os.path.join(CIKTI, "sapma_renk_olcegi.png"), dpi=120, bbox_inches="tight")
    print("tamam")
