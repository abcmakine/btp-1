"""Tasarim OML'inin yapim kesitlerini model uzerinde gosterir (yari saydam govde + renkli kesit egrileri).

  kirmizi : kuyruk borusu (oval yuva kesitleri, B-rep'ten olculen)
  turuncu : gecis bolgesi (boru ile on govde kesitlerinin karisimi)
  mavi    : on govde (super-elips kesitleri)
  yesil   : burun
  mor     : dengeleyici kesitleri (ust: y sabit, alt: z sabit)
Cikti: 03_cikti/render/tasarim/kesitler_*.png
"""
import os

import cadquery as cq
import numpy as np
import trimesh
import vtk

from oml_render import CIKTI, TASARIM, aktor, ciz

RENK = {0: (0.85, 0.15, 0.10), 1: (1.0, 0.55, 0.0), 2: (0.10, 0.35, 0.85), 3: (0.10, 0.65, 0.25)}
MOR = (0.55, 0.20, 0.70)


def cizgi_aktoru(egriler, renk, kalinlik=3.0):
    pts = vtk.vtkPoints()
    hucre = vtk.vtkCellArray()
    for P in egriler:
        ilk = pts.GetNumberOfPoints()
        for p in P:
            pts.InsertNextPoint(*p)
        cizgi = vtk.vtkPolyLine()
        cizgi.GetPointIds().SetNumberOfIds(len(P))
        for i in range(len(P)):
            cizgi.GetPointIds().SetId(i, ilk + i)
        hucre.InsertNextCell(cizgi)
    pd = vtk.vtkPolyData()
    pd.SetPoints(pts)
    pd.SetLines(hucre)
    mp = vtk.vtkPolyDataMapper()
    mp.SetInputData(pd)
    a = vtk.vtkActor()
    a.SetMapper(mp)
    a.GetProperty().SetColor(*renk)
    a.GetProperty().SetLineWidth(kalinlik)
    a.GetProperty().SetLighting(False)
    return a


def mesh_kesitleri(m, normal, degerler):
    egriler = []
    for d in degerler:
        k = m.section(plane_origin=np.array(normal) * d, plane_normal=normal)
        if k is not None:
            egriler += [h for h in k.discrete if len(h) > 5]
    return egriler


def step_mesh(ad):
    s = cq.importers.importStep(os.path.join(TASARIM, ad)).val()
    v, f = s.tessellate(0.05, 0.2)
    return trimesh.Trimesh(np.array([p.toTuple() for p in v]), np.array(f))


if __name__ == "__main__":
    d = np.load(os.path.join(TASARIM, "cekirdek_kesitleri.npz"))
    K, bolge = d["kesitler"], d["bolge"].astype(int)
    kapali = [np.vstack([k, k[:1]]) for k in K]
    aktorler = [cizgi_aktoru([kapali[i] for i in np.where(bolge == b)[0]], RENK[b]) for b in RENK]
    ust = step_mesh("ust_dengeleyici.step")
    alt = step_mesh("alt_dengeleyici.step")
    aktorler.append(cizgi_aktoru(mesh_kesitleri(ust, (0, 1, 0), np.arange(150, 245, 8.0)), MOR, 2.0))
    aktorler.append(cizgi_aktoru(mesh_kesitleri(alt, (0, 0, 1), np.arange(-145, 20, 10.0)), MOR, 2.0))

    ucak = trimesh.load(os.path.join(TASARIM, "ucak_oml.stl"))
    golge = aktor(ucak, renk=(0.80, 0.84, 0.90))
    golge.GetProperty().SetOpacity(0.35)
    gorus = {
        "kuyruk_iso": ((-1, 0.6, -0.9), (0, 1, 0), (742, 135, -50), 120),
        "kuyruk_yan": ((-1, 0, 0), (0, 1, 0), (742, 140, -40), 125),
        "kuyruk_ust": ((0, 1, 0), (0, 0, 1), (742, 120, -40), 125),
        "govde_iso": ((-1, 0.7, 0.8), (0, 1, 0), (742, 125, 90), 270),
    }
    for ad, (yon, yuk, odak, olcek) in gorus.items():
        ciz([golge] + aktorler, f"kesitler_{ad}.png", yon, yuk, odak, olcek, boyut=(1300, 950),
            baslik="kesitler - kirmizi: kuyruk borusu, turuncu: gecis, mavi: on govde, yesil: burun, "
                   "mor: dengeleyiciler")
    print("tamam")
