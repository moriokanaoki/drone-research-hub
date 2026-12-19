from pathlib import Path

import vtk
from build_m6_wetouter import make_model, END

def actor_for(part):
    verts, triangles = part.solid.tessellate(.35, .18)
    points = vtk.vtkPoints()
    for v in verts:
        points.InsertNextPoint(v.x,v.y,v.z)
    polys = vtk.vtkCellArray()
    for tri in triangles:
        polys.InsertNextCell(3)
        for i in tri:
            polys.InsertCellPoint(i)
    data = vtk.vtkPolyData()
    data.SetPoints(points)
    data.SetPolys(polys)
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputData(data)
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(*part.color[:3])
    actor.GetProperty().SetAmbient(.30)
    actor.GetProperty().SetDiffuse(.70)
    actor.GetProperty().SetSpecular(.13)
    return actor

renderer = vtk.vtkRenderer()
renderer.SetBackground(.94,.96,.98)
for part in make_model(12):
    renderer.AddActor(actor_for(part))
camera = renderer.GetActiveCamera()
camera.SetPosition(850,555,920)
camera.SetFocalPoint(0,0,END/2)
camera.SetViewUp(0,1,0)
camera.ParallelProjectionOn()
renderer.ResetCameraClippingRange()
camera.SetParallelScale(250)
window = vtk.vtkRenderWindow()
window.SetOffScreenRendering(1)
window.SetSize(1320,840)
window.AddRenderer(renderer)
window.Render()
image = vtk.vtkWindowToImageFilter()
image.SetInput(window)
image.Update()
writer = vtk.vtkPNGWriter()
writer.SetInputConnection(image.GetOutputPort())
writer.SetFileName(str(Path('outputs/VU200_M6_Compact_WetOuter_12Glands_preview.png')))
writer.Write()

