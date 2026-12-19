import glob, pandas as pd, numpy as np
from eng import run, trades_df, bars
from search import fam_maker
pd.set_option('display.width',250)
CFG={"central":dict(off=0.025,tp=0.01,sl=0,tmax=48,trend=0,dip=0),"ISpick":dict(off=0.02,tp=0.02,sl=0,tmax=48,trend=0,dip=20)}
A,B=pd.Timestamp("2024-01-01",tz="UTC"),pd.Timestamp("2026-12-01",tz="UTC")
def load(venue,c):
    if venue=="binance":
        d=bars(f"{c}USDT")[["open","high","low","close","volume"]]
    else:
        f=f"/home/user/data/us/{venue}_{c}.parquet"
        try: d=pd.read_parquet(f)
        except Exception: return None
    d=d[(d.index>=A)&(d.index<B)]
    idx=pd.date_range(A,B-pd.Timedelta("5min"),freq="5min")
    d=d.reindex(idx); cl=d.close.ffill()
    for k in ("open","high","low"): d[k]=d[k].fillna(cl)
    d["close"]=cl; d["volume"]=d.volume.fillna(0)
    return d.dropna()
def test(venue,coins,p,deeper=0.0):
    trs=[];vols={}
    for c in coins:
        d=load(venue,c)
        if d is None or len(d)<1000: continue
        o,h,l,cl=(d[k].values for k in("open","high","low","close"))
        e,x,side,tp,sl,tmax,off=fam_maker(d,p)
        ei,xi,r=run(o,h,l*(1+deeper),cl,np.asarray(e,bool),np.asarray(x,bool),side,tp,sl,tmax,off)
        t=trades_df(d,ei,xi,r,c); t["fillbar_usd"]=(d.volume.values*cl)[ei]; trs.append(t)
        vols[c]=float(np.median(d.volume.values*cl))
    return pd.concat(trs),vols
def stats(t,n,cost):
    days=(B-A).days; net=t.gross-cost
    dr=(net/n).groupby(t.t_out.dt.floor("D")).sum().reindex(pd.date_range(A,B,freq="D",inclusive="left"),fill_value=0)
    eq=(1+dr).cumprod()
    return dict(trades=len(t),per_day=round(len(t)/days,2),gross_bps=round(1e4*t.gross.mean(),1),win=round((t.gross>0).mean(),3),
                cagr=round(eq.iloc[-1]**(365.25/days)-1,3),dd=round((eq/eq.cummax()-1).min(),3),t=round(dr.mean()/dr.std()*np.sqrt(len(dr)),2))
coins_all=["BTC","ETH","SOL","XRP","DOGE","BNB","ADA","AVAX","LINK","LTC"]
for venue in ["binance","binanceus","coinbase"]:
    for name,p in CFG.items():
        for deeper in (0,0.001,0.003):
            t,v=test(venue,coins_all,p,deeper); n=t.sym.nunique()
            print(venue,name,f"through={deeper}",n,"coins",stats(t,n,0.001),"@0.4%RT:",stats(t,n,0.004)["cagr"],"@1.0%RT:",stats(t,n,0.01)["cagr"],flush=True)
        if name=="central":
            print("   median 5m $ volume:",{k:int(x) for k,x in v.items()}, " median fill-bar $vol:",int(t.fillbar_usd.median()))
            print("   by coin bps:",(t.groupby("sym").gross.mean()*1e4).round(0).to_dict(), "n:",t.groupby("sym").size().to_dict())
