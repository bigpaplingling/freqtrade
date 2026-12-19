import pandas as pd, numpy as np, itertools
from eng import *
from search import fam_maker, fam_rsi
pd.set_option('display.width',250)
def go(fn, tf, p, syms=SYMS, deeper=0.0):
    trs=[]
    for s in syms:
        d=bars(s,tf); o,h,l,c=(d[k].values for k in ("open","high","low","close"))
        e,x,side,tp,sl,tmax,off=fn(d,p)
        if deeper:  # require price to trade `deeper` beyond the limit to count as filled
            l2=l*(1+deeper); ei,xi,r=run(o,h,l2,c,np.asarray(e,bool),np.asarray(x,bool),side,tp,sl,tmax,off)
        else:
            ei,xi,r=run(o,h,l,c,np.asarray(e,bool),np.asarray(x,bool),side,tp,sl,tmax,off)
        t=trades_df(d,ei,xi,r,s); t["tmax_exit"]=False
        trs.append(t)
    return pd.concat(trs)
rows=[]
for off,tp,tmax,dip in itertools.product([0.01,0.015,0.02,0.025,0.03],[0.006,0.01,0.02],[12,48,144],[0,20]):
    p=dict(off=off,tp=tp,sl=0,tmax=tmax,trend=0,dip=dip)
    tr=go(fam_maker,"5min",p)
    sm=summarize(tr,nsyms=10)
    rows.append(dict(off=off,tp=tp,tmax=tmax,dip=dip,**{f"{k}_{a}":v for k in sm for a,v in sm[k].items() if a in("trades","per_day","gross_bps","win_gross","cagr@0.10","cagr@0.20","dd@0.10")}))
df=pd.DataFrame(rows); df.to_csv("/home/user/results/maker_neighbors.csv",index=False)
print(df.round(3).to_string(index=False))
