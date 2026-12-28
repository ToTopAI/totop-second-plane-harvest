"""Generate the offline screening page. No markers are encoded in the film."""
import json,sys,html
from pathlib import Path
from takes import anchors
here=Path(__file__).resolve().parent
root=here.parent
shot=json.loads((root/'review/contact_paths.json').read_text(encoding='utf8'))
assert not shot['summary']['intersections'] and shot['summary']['thread_slip']<1.e-5
pts=shot['shotB']
assert [o['frame'] for o in pts]==list(range(192,300))
walk=json.loads((root/'review/walking_contacts.json').read_text(encoding='utf8'))
pts=pts+[x for x in walk['upper'] if x['f']<388]
pins=[[p['grip'][:2],p['pull'][:2]]for p in pts]
def contact(f):
    data=json.loads((root/'work/anchors/arc_check'/('%04d.json'%f)).read_text(encoding='utf8'))['interaction']
    return [data['next_node'][:2],data['fore'][:2]]
foot=[contact(f)for f in range(344,391)]
assert all(all(abs(x-y)<.0001 for x,y in zip(*p))for p in foot[26:])
movie=json.loads((root/'render-plan.json').read_text(encoding='utf-8'))['output']
template=(here/'screening.html').read_text(encoding='utf-8')
def rendercoords(test):
    def normalize(p):
        return [round(a/w,6)for a,w in zip(p,[720.,1280.])]
    paths=[]
    for f in range(158,439):
        d=json.loads(anchors(f,test).read_text(encoding='utf8'))
        assert d['frame']==f
        line=d['paths'][0]
        pts=' '.join(f'{x:.2f},{y:.2f}'for x,y in line)
        paths.append([normalize(d['wing']),normalize(d['arm']),pts])
    return json.dumps(paths,separators=(',',':'))
def publish(output,filename,test=False):
    page=template.replace('__FILM__',html.escape(filename)).replace('__PINS__',json.dumps(pins,separators=(',',':')))
    page=page.replace('__WALK__',json.dumps(foot,separators=(',',':')))
    page=page.replace('__CORD__',rendercoords(test))
    if test:
        page=page.replace('href="review/final/contact.jpg"', 'href="../../review/final/contact.jpg"')
        page=page.replace('href="review/巨蛛换足_双屏对照.mp4"', 'href="../motion_trial/巨蛛换足_双屏对照.mp4"')
    assert '__CORD__' not in page
    assert '__WALK__' not in page and '__PINS__' not in page and '__FILM__' not in page
    output.write_text(page,encoding='utf8')
    print(output)
if '--test'in sys.argv:
    publish(root/'work/check'/'monitor.html','monitor.mp4',True)
elif '--preview'in sys.argv:
    publish(root/'work/check'/'monitor.html','../../'+movie,True)
else:publish(root/'逐帧看片.html',movie)
