import pandas as pd, numpy as np, sys
from scipy.optimize import minimize_scalar
src=sys.argv[1] if len(sys.argv)>1 else "/home/user/results/wick_oos_trades.csv"; cost=float(sys.argv[2]) if len(sys.argv)>2 else 0.001
t=pd.read_csv(src,parse_dates=["t_in","t_out"]).sort_values("t_in").reset_index(drop=True)
r=(t.gross-cost).values
# Kelly per trade (assumes independent trades: overstated, crash fills are correlated)
g=lambda f:-np.mean(np.log1p(f*r))
k=minimize_scalar(g,bounds=(0,20),method="bounded").x
print(f"trades {len(r)}, mean {r.mean()*1e4:.1f} bps, worst {r.min()*100:.1f}%, naive per-trade Kelly fraction {k:.2f} of equity per fill")
def sim(tr,f,max_expo=1.0):
    eq=1.0; open_=[]; curve=[]; skipped=0
    for ti,to,rr in zip(tr.t_in,tr.t_out,(tr.gross-cost).values):
        # close finished trades
        still=[]
        for (o_to,stake,orr) in open_:
            if o_to<=ti: eq+=stake*orr; curve.append((o_to,eq))
            else: still.append((o_to,stake,orr))
        open_=still
        committed=sum(s for _,s,_ in open_)
        stake=min(f*eq, max_expo*eq-committed)
        if stake<=0.0001*eq: skipped+=1; continue
        open_.append((to,stake,rr))
    for (o_to,stake,orr) in sorted(open_): eq+=stake*orr; curve.append((o_to,eq))
    c=pd.Series([v for _,v in curve],index=[x for x,_ in curve]).sort_index()
    return c,skipped
yrs=(t.t_in.max()-t.t_in.min()).days/365.25
print("per-fill size  CAGR   closed-trade maxDD  worst-day  skipped fills  stress: 10 slots all hit worst trade")
for f in [0.05,0.10,0.15,0.20,0.25,0.33,0.5,1.0]:
    c,sk=sim(t,f)
    cagr=c.iloc[-1]**(1/yrs)-1; dd=(c/c.cummax()-1).min()
    d=c.resample("D").last().ffill().pct_change().min()
    n=min(10,int(1/f)) if f<=1 else 1
    print(f"{f:>6.0%}  {cagr:7.1%}  {dd:8.1%}  {d:8.1%}  {sk:5d}   {n*f*r.min():.0%}")
# bootstrap ruin: resample whole days (keeps same-day crash clustering), 3-year paths
day=t.t_in.dt.floor("D"); days=pd.date_range(day.min(),day.max(),freq="D")
groups={d_:grp for d_,grp in t.groupby(day)}
rng=np.random.default_rng(0); N=400
print("bootstrap (400 x 3y, 10-day blocks): P(drawdown>30%), P(>50%), median CAGR")
for f in [0.10,0.20,0.33,0.5]:
    dd30=dd50=0; cg=[]
    for _ in range(N):
        blocks=[]; 
        while len(blocks)<len(days):
            s=rng.integers(0,len(days)-10); blocks+=list(days[s:s+10])
        parts=[]
        for i,d0 in enumerate(blocks[:len(days)]):
            if d0 in groups:
                gg=groups[d0].copy(); shift=days[i]-d0; gg["t_in"]+=shift; gg["t_out"]+=shift; parts.append(gg)
        tt=pd.concat(parts).sort_values("t_in")
        c,_=sim(tt,f); dd=(c/c.cummax()-1).min()
        dd30+=dd<-0.3; dd50+=dd<-0.5; cg.append(c.iloc[-1]**(1/yrs)-1)
    print(f"{f:>5.0%}  {dd30/N:5.1%}  {dd50/N:5.1%}  {np.median(cg):6.1%}")
