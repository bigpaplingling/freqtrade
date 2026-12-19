import sys, time, json, urllib.request, pandas as pd, numpy as np
venue=sys.argv[1]
START=int(pd.Timestamp("2024-01-01",tz="UTC").timestamp()); END=int(pd.Timestamp("2026-12-18",tz="UTC").timestamp())
H={"User-Agent":"research-client"}
def get(url):
    for k in range(6):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url,headers=H),timeout=30).read())
        except Exception as e:
            time.sleep(2*(k+1))
    return None
coins=sys.argv[2].split(",")
import os
for c in coins:
    if os.path.exists(f"/home/user/data/us/{venue}_{c}.parquet"): continue
    rows=[]
    if venue=="binanceus":
        t=START*1000
        while t<END*1000:
            r=get(f"https://api.binance.us/api/v3/klines?symbol={c}USDT&interval=5m&limit=1000&startTime={t}")
            if not r: break
            rows+= [[x[0]//1000,float(x[1]),float(x[2]),float(x[3]),float(x[4]),float(x[5])] for x in r]
            t=r[-1][0]+300000; time.sleep(0.12)
    else:
        if c=="BNB": continue
        t=START
        while t<END:
            e=min(t+300*300,END)
            r=get(f"https://api.exchange.coinbase.com/products/{c}-USD/candles?granularity=300&start={t}&end={e}")
            if r is None: print("fail",c,t); 
            elif isinstance(r,list): rows+=[[x[0],x[3],x[2],x[1],x[4],x[5]] for x in r]  # time,low,high,open,close,vol -> t,o,h,l,c,v
            t=e; time.sleep(0.11)
    if not rows: print(venue,c,"none",flush=True); continue
    d=pd.DataFrame(rows,columns=["t","open","high","low","close","volume"]).drop_duplicates("t").sort_values("t")
    d.index=pd.to_datetime(d.t,unit="s",utc=True); d=d.drop(columns="t")
    d.to_parquet(f"/home/user/data/us/{venue}_{c}.parquet"); print(venue,c,len(d),d.index[0],d.index[-1],flush=True)
