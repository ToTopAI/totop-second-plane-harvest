"""Cuticle, web data isolation and animated cable for the 05/06 unit.
To preserve the source file, all constraints here are transient to the render.
"""
from lib import *
class Barbs:
    def __init__(self):
        self.c=group('05 · 螯牙内脊',models)
        self.items=[]
        rng=np.random.default_rng(751)
        for side in ['R','L']:
            tooth=next(o for o in BEAST.all_objects if o.name.startswith('Hook   /') and o.name.endswith('.'+side))
            a=arr([v.co[:]for v in tooth.data.vertices]).reshape((-1,112,3))
            # Sample each ridge on the inside edge of that native cross section.
            # The outside ridge and the sharp, polished last quarter stay smooth.
            right=side=='R'
            idx=[22,26,30,34,37,40,43,47,50,53,56,59] if right else [25,29,32,36,40,44,47,51,55]
            direction=1 if right else -1
            for j,i in enumerate(idx):
                P=a[i]
                g=P.mean(0)
                score=P[:,0]*direction-P[:,1]*.129
                p=P[score.argsort()[-5:]].mean(0)
                # Each tip turns back into the socket to rasp the silk.
                length=rng.uniform(.042,.071)*(1.-.29*j/len(idx))*(1. if right else .78)
                if j in (3,9):length*=1.119
                if j in ((1,5,8,11) if right else (0,3,6,8)):length*=.63
                sz=.016*rng.uniform(.87,1.114)*(1.-.305*j/len(idx))
                start=p+.354*(g-p)
                path=[start,p,p+arr([direction*length*.66,-.009,length*.194]),p+arr([direction*length*1.085,-.021,length*rng.uniform(.601,.904)])]
                mesh0=sweep(path,[1.43*sz,sz,sz*.604,.0006],14,16,.848,.09)
                added=surface('齿脊.%s.%02d'%(side,j),mesh0,tooth.active_material,self.c,tooth)
                self.items.append((tooth,added,i))
        log('Retaining spurs:',len(self.items))
class Bake:
    def __init__(self,B):
        self.B=B
        self.record=[]
        for tag,o,j,us in B.strains:
            if not o.data.animation_data:continue
            # Let the scene evaluate the native keyed guide. Draw an independent
            # evaluated copy to keep a render-time dependency graph rebuild from
            # wiping the manually solved intermediate positions.
            guide=o.copy()
            guide.name='读条 · '+o.name
            guide.hide_render=True;guide.visible_camera=False
            guide.visible_shadow=False;guide.visible_glossy=False
            guide.visible_transmission=False;guide.visible_diffuse=False
            cables.objects.link(guide)
            data=guide.data.copy()
            data.animation_data_clear()
            o.data=data
            self.record.append((tag,o,guide,j,us))
        self.head=None
        self.tip=arr(sc['wing_anchor'])
        self.hook=obj('L1.7 ')
        log('Prepared physical bundles:',len(self.record))
    def pre(self):
        for tag,o,g,j,us in self.record:
            p=o.data.splines[0].points
            q=g.data.splines[0].points
            for x,y in zip(p,q):
                x.co=y.co
            o.data.update_tag()
    def audit(self,f,cab=None,extra=None):
        from bpy_extras.object_utils import world_to_camera_view as cam
        def scr(v):
            p=cam(sc,hero,V(v))
            return [float(p.x)*720,(1-float(p.y))*1280]
        origin=self.tip if cab is None else cab.anchor(self.tip)
        hook=arr(self.hook.matrix_world@(V(sc['front_contact'])-V(sc['foot_rest'])))
        paths=[]
        vis=[]
        for tag,o,g,j,us in self.record:
            if tag!='Te':continue
            p=o.data.splines[0].points
            v=arr([q.co[:3] for q in p])
            if j==0:head=v[0];end=v[-1]
            paths.append([scr(q)for q in v])
            vis.append([not o.hide_render,o.data.bevel_factor_start])
        fil=dict(frame=f,arm=scr(hook),wing=scr(origin),base=scr(head),grip=scr(end),error3d=[float(mag(head-origin)),float(mag(end-hook))],paths=paths,vis=vis)
        fil['interaction']=extra or {}
        if f>=166:
            assert fil['error3d'][1]<.000005,fil['error3d']
            assert fil['error3d'][0]<.000005,fil['error3d']
        log('Web anchor',f,'errors',fil['error3d'],'wing',fil['base'],'claw',fil['grip'])
        work=ROOT/'work'/'anchors'/args.get('name','proof')
        work.mkdir(exist_ok=True,parents=True)
        (work/('%04d.json'%f)).write_text(json.dumps(fil),encoding='utf8')
        return fil
