import sys,os
S=os.environ['S'];sys.argv=['x'];sys.path.insert(0,S+'/judge')
import judge as J
from concurrent.futures import ThreadPoolExecutor as T
J.J=S+'/judge/대조';J.sf=J.J+'/st.json';J.st={}
A=['iib16','cas_b','iib7483','ed1_10'];B=['cas_c','pum_list','ed1_7','ed2_4']
for a,b in zip(A,B):
    J.POOL['3']=[a];J.POOL['4']=[b];J.run('cal-'+a,[f'대조-{v}/{n}' for v in('신제품','회사소개','사업보고') for n in '34'])
