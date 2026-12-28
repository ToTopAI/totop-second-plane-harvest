"""Alternate full 06 pass using the exact same framing and geometry."""
import shotC as C
from tension import Carriers
links=Carriers(C.spiders)
def frame(f):
    C.frame(f)
    links.set(f)
