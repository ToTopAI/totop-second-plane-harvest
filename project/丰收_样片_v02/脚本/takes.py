"""One authoritative take per frame for grading, player tracks and QC."""
from pathlib import Path
base=Path(__file__).resolve().parents[1]
def take(f):
    assert 150<=f<484
    return 'depth' if 300<=f<450 else 'awake'
def native(f):
    return base/'work/test'/('%s_%04d.png'%(take(f),f))
def anchors(f,proof=False):
    return base/'work/anchors'/('arc_check'if proof else take(f))/('%04d.json'%f)
