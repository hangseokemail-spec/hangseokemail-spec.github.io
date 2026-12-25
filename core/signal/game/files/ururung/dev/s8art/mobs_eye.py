from kit import *
def eye(x,y,z,r,look=(0,0),brow=0,mad=1,sc=1.25,yaw=0,w=3):
    s=1 if x>0 else -1;L=[ball(r,'white',12,8,(1,.45,sc),w=w),ball(r*.62,'black',10,7,(1,.4,1.15),(-s*r*.12+look[0]*r,-r*.3,look[1]*r),w=w),ball(r*.2,'white',6,5,(1,.5,1),(-s*r*.12-r*.2,-r*.56,r*.32),w=w)]
    if mad: L.append(tf(tube([(-s*r*1.05,0,0),(0,-r*.12,r*.16),(s*r*1.1,0,r*.62)],lambda t:r*(.2+.12*math.sin(t*pi)),'black',5,flat=.6,w=2),(0,-r*.42,r*(sc*.78))))
    return tf(join(L),(x,y,z),(0,0,yaw))
