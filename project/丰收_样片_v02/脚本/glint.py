"""Refine ocean specularity under clear air without repeating the cloud solve."""
from sky_open import *
@njit(parallel=True,fastmath=True)
def calc(C):
    H,W=C.shape[:2]
    for j in prange(H):
        zdir=((j+.5)/H-.5)*24/23.
        if zdir>=-.093:continue
        q=1./-zdir;h=min(1.,(-zdir-.093)*10.8)
        for i in range(W):
            if C[j,i,3]<.00002:continue
            xdir=((i+.5)/W-.5)*14/23.
            ripple=fb(xdir*q*4.1,q*8.4,3.2,6,.518)
            position=exp(-((xdir-.062)/.049)**2-((zdir+.216)/.111)**2)
            old=position*(max(0.,ripple+.193*fb(xdir*q*38.,q*86.,.13,3,.55)+.096)**4)*123
            xa=xdir*q
            freq=fb(xa*233.,q*422.,.934,4,.57)
            peak=fb(xa*65.,q*165.,5.13,5,.54)
            mid=.12*ripple+.41*peak+.69*freq
            glint=position*(.061+.013*ripple+.027*peak+max(0.,mid+.031)**6*73.)
            delta=C[j,i,3]*h*(glint-old)
            C[j,i,0]+=delta;C[j,i,1]+=.893*delta;C[j,i,2]+=.753*delta
    return C
A=np.load(root/'work/cache/sky2184.npy')
C=calc(A)
np.save(root/'work/cache/sea2184.npy',C)
print('open sky',C.shape,C.min(),C.max())
L=C[::-1,:,:3]*1.18
rgb=np.uint8(np.clip(((L*(2.51*L+.03))/(L*(2.43*L+.59)+.14))**.4545*255,0,255))
rgb.tofile(root/'work/cache/open2184.rgb')
