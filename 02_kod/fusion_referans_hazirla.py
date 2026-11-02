"""Fusion icin referans geometriyi hazirlar: monte edilmis STL'ler (onarilmis) ve fillet'siz paneller,
simetri duzlemi x = 0 olacak sekilde (x - X_SIM) kaydirilir. y ve z degismez: gunlukteki ve koddaki
olculer (Z_SON, kok_y ...) ayni kalir.

STL onarimi:
  - sol taraf parcalari aynalanirken ucgen sirasi cevrilmemis (normaller iceri, hacim negatif) -> ters cevrilir
  - kanat_uc: kopya koseler birlestirilir, dejenere ve tekrarlanan ucgenler atilir
Cikti: 03_cikti/fusion/stl/*.stl, 03_cikti/fusion/paneller/*.step
"""
import glob
import os

import cadquery as cq
import trimesh

from govde_cad import X_SIM
from montaj import KOK

MONTAJ = os.path.join(KOK, "03_cikti", "montaj")
PANELLER = os.path.join(KOK, "03_cikti", "oml", "paneller")
CIKTI = os.path.join(KOK, "03_cikti", "fusion")


def onar(m):
    m.merge_vertices(digits_vertex=3)          # kanat_uc: 0.001 mm'den yakin kopya koseler sifir alanli seritler birakiyor
    m.update_faces(m.nondegenerate_faces())
    m.update_faces(m.unique_faces())
    m.remove_unreferenced_vertices()
    if m.volume < 0:
        m.invert()
    trimesh.repair.fix_normals(m, multibody=True)
    return m


if __name__ == "__main__":
    os.makedirs(os.path.join(CIKTI, "stl"), exist_ok=True)
    os.makedirs(os.path.join(CIKTI, "paneller"), exist_ok=True)
    for f in sorted(glob.glob(os.path.join(MONTAJ, "*.stl"))):
        ad = os.path.basename(f)[:-4]
        m = onar(trimesh.load(f))
        m.apply_translation((-X_SIM, 0, 0))
        print(f"{ad:14s} kapali={m.is_watertight} hacim_gecerli={m.is_volume} hacim={m.volume / 1e3:6.1f} cm3",
              flush=True)
        m.export(os.path.join(CIKTI, "stl", ad + ".stl"))
    for f in sorted(glob.glob(os.path.join(PANELLER, "*.step"))):
        ad = os.path.basename(f)[:-5]
        s = cq.importers.importStep(f).val().translate(cq.Vector(-X_SIM, 0, 0))
        bb = s.BoundingBox()
        print(f"{ad:16s} gecerli={s.isValid()} x {bb.xmin:6.1f}..{bb.xmax:6.1f}", flush=True)
        cq.exporters.export(cq.Workplane().add(s), os.path.join(CIKTI, "paneller", ad + ".step"))
