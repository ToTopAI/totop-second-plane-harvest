"""Spot contact, sub-frame continuity diagnostics, and fixed-camera control.

The projection uses a locked camera sampled at 358. All comparison frames
use that same matrix; camera movement contributes zero to these distances.
"""
from pathlib import Path
import json,os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
root=Path(__file__).resolve().parents[1]
review=root/'review'
def read(rel):
    return json.loads((root/rel).read_text(encoding='utf-8'))
row={f:read('work/anchors/arc_check/%04d.json'%f) for f in range(150,450)}
audit={f:d['interaction'] for f,d in row.items()}
mesh=read('review/contact_v2.json')
a=np.load(root/'work/cache/performance.npz')
matrix=np.load(root/'work/cache/frustum.npz')['matrix'][58]
wh=np.array([720.,1280.])
length=lambda p:np.linalg.norm(p,axis=-1)
def project(pt):
    q=pt@matrix[:,:3].T+matrix[:,3]
    assert (q[...,3]>0).all()
    return (.5+.5*q[...,:2]/q[...,3:]*[1.,-1.])*wh
def path(x,lo=312,hi=390):
    seq=project(x[lo-150:hi-149])
    d=length(np.diff(seq,axis=0))
    extent=length(seq[:,None]-seq[None,:])
    i,j=np.unravel_index(extent.argmax(),extent.shape)
    return dict(max_span_px=round(float(extent[i,j]),3),span_frames=[lo+int(i),lo+int(j)],path_px=round(float(d.sum()),3),
                max_step_px=round(float(np.max(d)),3),step_frame=lo+1+int(np.argmax(d)),median_step_px=round(float(np.median(d)),3))
assert length(project(a['grip'][208,0])-wh*audit[358]['fore'][:2])<.02
assert length(project(a['center'][208])-wh*audit[358]['head'][:2])<.02
locked={str(k):path(a['grip'][:,i]) for i,k in enumerate(a['labels'])}
locked['thorax']=path(a['center'])
locked['aircraft_on_sling']=path(a['sling'])
note='Measured at a constant camera matrix from frame 358 over 312–390. Screen equivalents at 720 × 1280, no zoom or camera travel added.'
trace={f:q['glass'] for f,q in audit.items() if f>=300}
wrap={f:q['junction_gap'] for f,q in audit.items() if f<192 or f>=300}
gaps={f:float(length((np.array(q['fore'][:2])-q['old_wrap'][:2])*wh))for f,q in audit.items() if f in wrap}
assert max(wrap.values())<.00001
assert max(gaps[f] for f in range(188,192))<.05 and max(gaps[f]for f in range(300,345))<.05
assert gaps[184]>35 and gaps[358]>24
assert gaps[370]>70
bent=[(f,v)for f,v in audit.items() if 'pressure' in v and abs(v['pressure'])>1.e-7]
assert [f for f,v in bent]==list(range(372,400))
main=max(bent,key=lambda p:p[1]['pressure'])
second=min(bent,key=lambda p:p[1]['pressure'])
assert main[0]==378 and second[0]in [385,386]
assert 30.<-main[1]['tip_bend'][1]<43. and 9.<second[1]['tip_bend'][1]<17.
assert max(q['enamel_error']for f,q in bent)<.000007
fixed=[r['fixed'] for f,r in trace.items()]
assert all(b>=a for a,b in zip(fixed,fixed[1:])) and fixed[-1]>0
hooks=np.array([length((np.array(audit[f]['fore'][:2])-audit[f]['next_node'][:2])*wh) for f in range(344,391)])
steps={}
for label in a['labels']:
    I=[f for f in audit if label in audit[f]['support']]
    steps[str(label)]=[f for f in I if f>150 and f-1 not in I]
assert steps['R1']==[188,370],steps
assert mesh['samples']==300 and mesh['min_support']>=5 and not mesh['faults']
summary=dict(intersections=mesh['faults'],thread_slip=max(mesh['max_slip'],max(v['pins'] for v in audit.values())),
             joint_gap=mesh['max_gap'],support_min=min(len(q['support']) for q in audit.values()),
             min_clearance=min(v['clearance'] for v in audit.values() if 'clearance' in v),
             new_grips=steps,wing_up=main[0],wing_bend_px=main[1]['tip_bend'],wing_down=second[0],overshoot_px=second[1]['tip_bend'],wing_adhesive_slip=max(q['enamel_error']for f,q in bent),
             old_wrap_slip=max(wrap.values()),airborne_separation_184_px=gaps[184],airborne_separation_358_px=gaps[358],glass_first_fixed=min(f for f,q in trace.items() if q['fixed']),
             glass_fully_set=min(f for f,q in trace.items() if q['fixed']==fixed[-1]),glass_points=fixed[-1],
             glass_max_slip=max(v['slip'] for v in trace.values()),hull_pin_error=max(q.get('sling_slip',0.)for q in audit.values()),
             approach_px=round(float(hooks[:26].max()),4),max_slip_after_370_px=round(float(hooks[26:].max()),5))
assert summary['support_min']>=5 and summary['approach_px']>20 and summary['max_slip_after_370_px']<.05
assert max(summary[k]for k in ['thread_slip','glass_max_slip','hull_pin_error','joint_gap'])<1e-5
shotB=[dict(frame=f,grip=audit[f]['fore'],pull=audit[f]['grasp'],jet=audit[f]['sling'],wing=(np.array(row[f]['wing'])/wh).tolist()) for f in range(192,300)]
detail=dict(summary=summary,locked=locked,projection=note,shotB=shotB,glass=trace,
    units='Lengths in scene units except fields marked px. Glass adhesion is in the window local system. Contact points are checks on sampled meshes and curves, not a fluid or tensile simulation.')
(review/'contact_paths.json').write_text(json.dumps(detail,indent=1,ensure_ascii=False),encoding='utf-8')
print('Motion',summary)
print('Fixed-camera projection',locked)
