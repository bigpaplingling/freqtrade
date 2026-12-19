import pandas as pd, numpy as np
from eng import *
rows=[]
for s in SYMS:
    d=bars(s,"1D")
    c=d.close
    for per,(a,b) in {"IS":("2021-01-01","2023-12-31"),"OOS":("2024-01-01","2026-11-30")}.items():
        x=c[a:b]; yrs=(x.index[-1]-x.index[0]).days/365.25
        rows.append((s,per,(x.iloc[-1]/x.iloc[0])**(1/yrs)-1,(x/x.cummax()-1).min()))
b=pd.DataFrame(rows,columns=["sym","per","cagr","dd"]).pivot(index="sym",columns="per")
print(b.round(3))
# equal-weight daily rebalanced
r=pd.concat({s:bars(s,"1D").close.pct_change() for s in SYMS},axis=1).mean(axis=1)
for a,bb in [("2021-01-01","2023-12-31"),("2024-01-01","2026-11-30")]:
    e=(1+r[a:bb]).cumprod(); yrs=len(e)/365.25
    print("EW",a,round(e.iloc[-1]**(1/yrs)-1,3),round((e/e.cummax()-1).min(),3))
# funding carry
f=pd.read_parquet(D+"funding.parquet"); f["t"]=pd.to_datetime(f.calc_time,unit="ms",utc=True)
f["y"]=f.t.dt.year
ann=f.groupby(["sym","y"]).last_funding_rate.mean()*3*365
print((ann.unstack()*100).round(1))
# carry switch: hold delta-neutral when trailing 7d avg funding (ann) > thr; cost 4 legs * c per switch
for s in ["BTCUSDT","ETHUSDT"]:
    g=f[f.sym==s].set_index("t").last_funding_rate
    g=g[~g.index.duplicated()]
    for thr in [0.0,0.05,0.10]:
        for c in [0.0005,0.002]:
            sig=(g.rolling(21).mean()*3*365>thr).shift(1).fillna(False)
            pnl=g*sig - sig.astype(int).diff().abs().fillna(0)*2*c
            for a,bb in [("2021","2023"),("2024","2026")]:
                x=pnl[a:bb]; yrs=(x.index[-1]-x.index[0]).days/365.25
                print(s,thr,c,a,"ann%",round(100*x.sum()/yrs,2),"in-market%",round(100*sig[a:bb].mean()))
