"""Composite rig for the complete capture and bank, frames 150-449."""
from lib import *
import clutch
section=args.get('camp','C')
if section=='C':
    args['region']='top'
    import shotF as root
    args.pop('region')
    core=root.C.B;cab=root.C.cab
elif section=='B':
    import shotB as root
    core=root;cab=None
elif section=='P':
    import shotP as root
    core=root.B;cab=root.cab
else:raise ValueError(section)
teeth=clutch.Barbs()
solver=clutch.Bake(core)
if section=='C':
    if 'newstance' in args:from bridge import ContactArc
    else:from diverter import ContactArc
    guide_arc=ContactArc(solver,root.C.captive.group)
if section=='P':
    from snag import Snag
    snag=Snag(cab,solver)
def frame(f):
    solver.pre()
    root.frame(f)
    if section=='P':snag.set(f)
    if section=='C':guide_arc.motion(f)
    for tag,o,guide,j,u in solver.record:
        o.data.update_tag()
def audit(f):
    return solver.audit(f,cab,guide_arc.proof if section=='C' else {})
