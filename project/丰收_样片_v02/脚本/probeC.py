"""Extract the approved camera frustum and wing kinematics without rendering."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lib import *
sc.camera=hero;sc.render.resolution_x=720;sc.render.resolution_y=1280;sc.render.resolution_percentage=100
import shotC as C
info=[];anchor=[]
for f in range(300,450):
    sc.frame_set(f);C.view(f);bpy.context.view_layer.update()
    M=hero.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(),x=720,y=1280)@hero.matrix_world.inverted()
    info.append(arr(M));anchor.append(C.cab.anchor(arr(sc['wing_anchor'])))
    if f in (355,375,395,412,427):log('Camera',f,to_screen(O+arr((.067,1.21,-.6))))
np.savez(ROOT/'work/cache/frustum.npz',matrix=arr(info),tip=arr(anchor))
