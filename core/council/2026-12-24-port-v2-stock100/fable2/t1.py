import sys; sys.path.insert(0,'/tmp/fable2'); from core import *
S=pickle.load(open('/tmp/st/sl.pkl','rb'))
print('dates equal', S['D']==D, N, D[0], D[-1])
t=time.time()
for wd in (4,'wl'):
    fri=checkdays(wd)
    i0,TE=boards(EQ,'SPY',fri); _,TD=boards(EQ+BG,'BIL',fri); _,TO=boards(EQ+BG[:4],'BIL',fri)
    z=np.zeros(N); o=np.ones(N)
    rE,_,_=run(i0,TE,TD,z,fri); rD,_,_=run(i0,TE,TD,o,fri)
    print(wd,'E sleeve mine',mdd(rE)[:2],'D',mdd(rD)[:2], 'n checks',len(TE))
    if wd==4:
        print('  pkl E',mdd(S[('E',4)])[:2],'BG',mdd(S[('BG',4)])[:2], 'maxdiff', np.abs(rE-S[('E',4)]).max(), np.abs(rD-S[('BG',4)]).max())
    f=stage()
    for nm,T in (('BG',TD),('BO',TO)):
        r,tt,n=run(i0,TE,T,f,fri)
        print(' TRUE combined',wd,nm,'%.1f/%.1f %s'%mdd(r),'5y %.1f/%.1f'%mdd(r,dt.date(2021,12,22))[:2] if 0 else mdd(r,dt.date(2021,12,22))[:2],'turnover/yr %.2f trades %d'%(tt/20,n))
print(time.time()-t)
