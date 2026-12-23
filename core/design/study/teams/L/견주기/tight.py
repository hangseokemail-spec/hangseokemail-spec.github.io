# 되붙임: 상대를 크고 온전하게 다시 자른 그림(pool2)과 한 판 더. 본선 상태는 바꾸지 않는다.
import sys,os,shutil
S=os.environ['S'];rn=sys.argv[1];sl=sys.argv[2:];sys.argv=['x'];sys.path.insert(0,S+'/judge')
import judge as J
for n in('jaz','hea5','hea4'): shutil.copy(f'{S}/aw/pool2/{n}.jpg',f'{S}/aw/pool/{n}_t.jpg')
J.J=S+'/judge/되붙임';os.makedirs(J.J,exist_ok=True);J.sf=f'{J.J}/{rn}.json';J.st={}
J.POOL={'1':['jaz_t'],'2':['hea'],'3':['hea5_t'],'4':['hea4_t']}
J.run(rn,sl)
