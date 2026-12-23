"""Stoke scale scenarios (12/22 pressure test): synthetic day types must land in the ranges a skier would put them.
Run: python3 tests/stoke_scale.py"""
import sys,json,copy
import os
__file__=os.path.join(os.path.dirname(os.path.abspath(__file__)),'stoke_regress.py')
src=open(__file__).read().split('fails = 0')[0]
src=src.replace('o.s=[0,1,2,3,4].map(i=>stokeScore(i).s);o.why=[0,1,2].map(','o.s=[0,1,2,3,4].map(i=>stokeScore(i).s);o.w3=stokeScore(3).why2.join(" | ");o.why=[0,1,2].map(',1)
exec(src)
BASE=json.load(open(os.path.join(os.path.dirname(__file__),'fixtures','2026-12-22-630am.json')))
EXP={'A':(3,5),'B':(4,6),'C':(2,4),'D':(6,8),'E':(9,10),'F':(6,8),'G':(5,7),'H':(1,2),'I':(2,3),'J':(6,8),'K':(4,5),'M':(1,3),'N':(4,6),'O':(3,4),'Q':(8,10)}
bad=[]
def blk(T=20,cc=50,snow=0,rain=0,g=12):
    return dict(ss=snow/3,sv=snow/3*0.7,sb=snow/3*0.5,rv=rain/3,rb=rain/3,tv=T,ts=T-6,tb=T+3,fz=0,g=g,cc=cc)
def day(T=20,cc=50,snow=0,rain=0,g=12,ovT=None,ovsnow=0,Ts=None):
    Ts=Ts or (T,T,T)
    return dict(ov=dict(blk(ovT if ovT is not None else T-5,cc,0,0,g),ss=ovsnow,sv=ovsnow*0.7),blocks={k:blk(t,cc,snow,rain,g) for k,t in zip(('AM','Mid','PM'),Ts)})
def run(name,d1,d2,d3,start='2027-01-11'):
    d=copy.deepcopy(BASE); import datetime
    s0=datetime.date.fromisoformat(start)
    for i,dd in ((1,d1),(2,d2),(3,d3)):
        r=d['report'][i]; r['day']=str(s0+datetime.timedelta(i-1)); r['verdict']='Firm'
        r['ov'].update(dd['ov']); [r['blocks'][k].update(dd['blocks'][k]) for k in dd['blocks']]
    # day 4 neutral
    d['report'][4]['day']=str(s0+datetime.timedelta(3))
    d['resort']['report_history']=[]
    o=probe(d,"2026-12-22T15:40:00Z"); v=o['s'][3]; print(f"{name:42s} {v:>3}  {o.get('w3','')[:150]}")
    lo,hi=EXP.get(name[0],(0,10))
    if not lo<=v<=hi: bad.append(name+' = '+str(v))
N=day()
melt=day(T=40,cc=80)
S=[
 ("A ordinary: cold, partly cloudy, no snow 3d", melt,N,N),
 ("B bluebird groomer day", melt,N,day(cc=5)),
 ("C grey flat light, no snow", melt,N,day(cc=95)),
 ("D 6in cold, snowing, grey", melt,N,day(T=18,cc=95,snow=6)),
 ("E 12in cold blower, grey", melt,N,day(T=15,cc=95,snow=12)),
 ("F day after 12in, bluebird cold", melt,day(T=15,cc=95,snow=12),day(T=15,cc=5)),
 ("G 2 days after 12in, partly cloudy", day(T=15,cc=95,snow=12),N,N),
 ("H rain day", N,N,day(T=38,cc=95,rain=0.6)),
 ("I day after rain, bluebird cold (12/12)", N,day(T=38,cc=95,rain=0.6),day(T=24,cc=5)),
 ("J spring corn, bluebird", day(ovT=24,Ts=(34,46,44),cc=10),day(ovT=24,Ts=(34,46,44),cc=10),day(ovT=24,Ts=(34,46,44),cc=10)),
 ("K spring slush, no refreeze", day(ovT=36,Ts=(42,52,50),cc=30),day(ovT=36,Ts=(42,52,50),cc=30),day(ovT=36,Ts=(42,52,50),cc=30)),
 ("L windy 45mph gusts, no snow", melt,N,day(cc=40,g=45)),
 ("M wind hold 60mph", melt,N,day(cc=60,g=60)),
 ("N 6in heavy wet at 32F", melt,N,day(T=32,cc=95,snow=6)),
 ("O arctic -5F bluebird", melt,N,day(T=0,cc=5,g=15)),
 ("P 3in fluff, grey", melt,N,day(T=18,cc=95,snow=3)),
 ("Q 6in then bluebird same day", melt,N,day(T=18,cc=20,snow=6)),
]
for s in S: run(*s)
run("R Saturday 6in cold, grey", melt,N,day(T=18,cc=95,snow=6),start='2027-01-14')
run("S Saturday bluebird groomer", melt,N,day(cc=5),start='2027-01-14')
print("SCALE FAIL: " + "; ".join(bad) if bad else "SCALE OK"); sys.exit(1 if bad else 0)
