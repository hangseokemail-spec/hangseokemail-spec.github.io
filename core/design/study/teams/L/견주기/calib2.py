import sys,os
S=os.environ['S'];sys.argv=['x'];sys.path.insert(0,S+'/judge')
import judge as J
J.J=S+'/judge/대조';J.sf=J.J+'/st2.json';J.st={}
for i,(a,b,c) in enumerate(zip(['cmx1','adi_cov','cas_a','ed2_6'],['ed1_4','ed1_10','cmx25','ed1_3'],['ed2_5','ed1_10','ed1_4','cas_b'])):
    J.POOL.update({'1':[a],'2':[b],'4':[c]});J.run(f'cb-{i}',[f'대조-{v}/{n}' for v in('신제품','회사소개','사업보고') for n in ('124' if i==0 else '12')])
