import pandas as pd, numpy as np
from eng import *
from search import fam_maker
from robust import go
pd.set_option('display.width',250)
cfgs={"IS-pick off2/tp2/4h/dip20":dict(off=0.02,tp=0.02,sl=0,tmax=48,trend=0,dip=20),
      "central off2.5/tp1/4h":dict(off=0.025,tp=0.01,sl=0,tmax=48,trend=0,dip=0)}
for name,p in cfgs.items():
    print("=====",name)
    for deeper in [0,0.001,0.003,0.005]:
        tr=go(fam_maker,"5min",p,deeper=deeper); sm=summarize(tr,nsyms=10,costs=(0.0005,0.001,0.002))
        print(f" fill needs {deeper*100:.1f}% through:", {k:{a:round(v,3) for a,v in sm[k].items() if a in('per_day','gross_bps','win_gross','cagr@0.05','cagr@0.10','dd@0.10')} for k in sm})
    tr=go(fam_maker,"5min",p)
    tr["net"]=tr.gross-0.001
    print(" by year: trades, mean bps, win, sum of net/10 (approx annual return)")
    g=tr.groupby(tr.t_in.dt.year).agg(n=("net","size"),bps=("gross",lambda x:1e4*x.mean()),win=("gross",lambda x:(x>0).mean()),ret=("net",lambda x:x.sum()/10))
    print(g.round(3).to_string())
    print(" by coin OOS:"); o=tr[tr.t_in>=IS_END]
    print(o.groupby("sym").agg(n=("net","size"),bps=("gross",lambda x:1e4*x.mean()),ret=("net",lambda x:x.sum()/10)).round(3).T.to_string())
    print(" worst trades:", (o.gross.nsmallest(5)*100).round(2).tolist())
    d=(o.net/10).groupby(o.t_out.dt.floor("D")).sum(); print(" worst days %:", (d.nsmallest(5)*100).round(2).to_dict())
    print(" max same-time open positions:", o.apply(lambda r: ((o.t_in<=r.t_in)&(o.t_out>r.t_in)).sum(),axis=1).max())
