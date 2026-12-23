import sys,os
S=os.environ['S'];n=int(sys.argv[1]);sys.argv=['x'];sys.path.insert(0,S+'/judge')
import judge as J
P=[('soe','heg_num','pole','cas_c'),('hip','cas_b','cas_b','gos_toc'),('jaz','sha','ecl','hea4'),('kin','hea','hea5','ir'),('cas_a','bal','mus','tec')][n]
J.J=f'{S}/judge/대조{n}';os.makedirs(J.J,exist_ok=True);J.sf=J.J+'/st.json';J.st={}
J.POOL={str(i+1):[p] for i,p in enumerate(P)}
J.run(f'c3-{n}',[f'대조-{v}/{i}' for v in('수업','연구발표','행사안내') for i in '1234'])
