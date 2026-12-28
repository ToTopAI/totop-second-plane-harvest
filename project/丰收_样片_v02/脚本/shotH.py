"""Feature retake with a single continuous performance from the engine to the nest."""
from lib import *
args['newstance']='1'
import shotG as G
from perform import Performer
live=Performer(G.core,G.solver)
from lip import Wing
edge=Wing(G.cab)
if G.section=='C':
    from release import Peel
    shed=Peel(live)
elif G.section=='P':
    from release import SetDown
    shed=SetDown(live)
G.core.bearing=live.set
bend=G.section=='C' and 'elastic' in args
if bend:
    from spar import Flex
    spar=Flex(G.cab,G.solver,live,edge)
def frame(f):
    if bend:spar.prepare(f)
    G.frame(f)
    edge.show(f)
    if bend:spar.set()
    if G.section in ('P','C'):shed.set(f)
def audit(f):
    check=live.proof(f)
    if bend:check.update(spar.proof())
    if G.section in ('P','C'):check.update(shed.proof(f))
    if G.section=='C':
        hit=G.root.C.mulberry
        check['glass']=dict(fixed=hit.fixed,slip=hit.slip)
        check['sling_slip']=G.root.C.captive.knot_error
        check['next_node']=to_screen(live.net.junc[2].knot)
        check['node_xyz']=live.net.junc[2].knot.tolist()
        check['active_support']=[l.label for l in live.net.active]
        check['focal_distance']=float(hero.data.dof.focus_distance)
        check['aperture']=float(hero.data.dof.aperture_fstop)
    out=G.solver.audit(f,G.cab,dict(**(G.guide_arc.proof if G.section=='C' else {}),**check))
    return out
