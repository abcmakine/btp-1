"""STL parcalarini VTK ile gölgeli olarak (ekransiz) render eder.

Kullanim: py -3.12 vtk_render.py cikti.png parca1.stl [parca2.stl ...] [--gorunum iso|ust|on|yan]
Birden fazla dosya verilirse ayni sahnede birlikte cizilir.
"""
import sys

import vtk


def render(stl_yollari, cikti, gorunum="iso", boyut=(900, 700)):
    ren = vtk.vtkRenderer()
    ren.SetBackground(0.97, 0.97, 0.95)
    renkler = [(0.62, 0.70, 0.78), (0.85, 0.55, 0.40), (0.55, 0.75, 0.55), (0.80, 0.75, 0.45),
               (0.65, 0.55, 0.80), (0.50, 0.70, 0.75)]
    for i, yol in enumerate(stl_yollari):
        okuyucu = vtk.vtkSTLReader()
        okuyucu.SetFileName(yol)
        normaller = vtk.vtkPolyDataNormals()
        normaller.SetInputConnection(okuyucu.GetOutputPort())
        normaller.SetFeatureAngle(35)
        eslem = vtk.vtkPolyDataMapper()
        eslem.SetInputConnection(normaller.GetOutputPort())
        aktor = vtk.vtkActor()
        aktor.SetMapper(eslem)
        aktor.GetProperty().SetColor(*renkler[i % len(renkler)])
        ren.AddActor(aktor)

    kamera = ren.GetActiveCamera()
    yonler = {"iso": ((1, -1, 0.8), (0, 0, 1)), "ust": ((0, 0, 1), (0, 1, 0)),
              "on": ((1, 0, 0), (0, 0, 1)), "yan": ((0, -1, 0), (0, 0, 1)),
              "alt": ((0, 0, -1), (0, 1, 0))}
    if gorunum in yonler:
        yon, yukari = yonler[gorunum]
    else:  # "x,y,z/x,y,z" biciminde ozel bakis ve yukari yonu
        a, b = gorunum.split("/")
        yon = tuple(float(t) for t in a.split(","))
        yukari = tuple(float(t) for t in b.split(","))
    kamera.SetPosition(*yon)
    kamera.SetFocalPoint(0, 0, 0)
    kamera.SetViewUp(*yukari)
    kamera.ParallelProjectionOn()
    ren.ResetCamera()

    pencere = vtk.vtkRenderWindow()
    pencere.SetOffScreenRendering(1)
    pencere.AddRenderer(ren)
    pencere.SetSize(*boyut)
    pencere.Render()
    goruntu = vtk.vtkWindowToImageFilter()
    goruntu.SetInput(pencere)
    goruntu.Update()
    yazici = vtk.vtkPNGWriter()
    yazici.SetFileName(cikti)
    yazici.SetInputConnection(goruntu.GetOutputPort())
    yazici.Write()


if __name__ == "__main__":
    argumanlar = sys.argv[1:]
    gorunum = "iso"
    if "--gorunum" in argumanlar:
        i = argumanlar.index("--gorunum")
        gorunum = argumanlar[i + 1]
        del argumanlar[i:i + 2]
    render(argumanlar[1:], argumanlar[0], gorunum)
