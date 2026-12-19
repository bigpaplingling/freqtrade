import pandas as pd, numpy as np, itertools
from eng import *
rows=[]
for tf in ["1h","4h","1D"]:
    C=pd.concat({s:bars(s,tf).close for s in SYMS},axis=1).dropna()
    R=C.pct_change()
    for L,H,k,mode,mkt in itertools.product([1,3,6,12,24,72],[1,3,6,24],[1,2,3],["rev","mom"],["long","ls"]):
        past=C.pct_change(L)
        rk=past.rank(axis=1,ascending=(mode=="rev"))  # rank 1 = pick
        reb=np.arange(len(C))%H==0
        w=(rk<=k).astype(float)/k
        if mkt=="ls":
            w=w-(rk>len(SYMS)-k).astype(float)/k
            w=w/2
        w=w.where(pd.Series(reb,index=C.index),np.nan).ffill()
        pos=w.shift(1)
        gross=(pos*R).sum(axis=1)
        turn=(pos.diff().abs().sum(axis=1))
        for per,(a,b) in {"IS":("2021-01-01","2023-12-31"),"OOS":("2024-01-01","2026-11-30")}.items():
            g=gross[a:b]; t=turn[a:b]; yrs=(g.index[-1]-g.index[0]).days/365.25
            row=dict(tf=tf,L=L,H=H,k=k,mode=mode,mkt=mkt,per=per,turn_per_day=t.sum()/(yrs*365.25),gross_ann=g.mean()*len(g)/yrs)
            for c in [0.001,0.002,0.005,0.012]:
                n=g-t*c/2   # c is round-trip; turnover counts each side
                e=(1+n).cumprod()
                row[f"cagr@{c*100:.2f}"]=e.iloc[-1]**(1/yrs)-1 if e.iloc[-1]>0 else -1
                row[f"dd@{c*100:.2f}"]=(e/e.cummax()-1).min()
            rows.append(row)
df=pd.DataFrame(rows); df.to_csv("/home/user/results/xsec.csv",index=False)
p=df.pivot_table(index=["tf","L","H","k","mode","mkt"],columns="per",values=["cagr@0.20","cagr@0.10","dd@0.20","gross_ann","turn_per_day"])
p.columns=[f"{a}_{b}" for a,b in p.columns]
print(len(p),"variants; corr IS/OOS gross:",round(p["gross_ann_IS"].corr(p["gross_ann_OOS"]),2))
pd.set_option('display.width',250)
print(p.sort_values("cagr@0.20_IS",ascending=False).head(12).round(3).to_string())
print("OOS best (for reference only, not a selection):"); print(p.sort_values("cagr@0.20_OOS",ascending=False).head(5).round(3).to_string())
