import glob, zipfile, io, pandas as pd, numpy as np, os
R="/home/user/data/raw/"; O="/home/user/data/"
def load(pattern):
    fs=sorted(glob.glob(R+pattern)); dfs=[]
    for f in fs:
        with zipfile.ZipFile(f) as z:
            raw=z.read(z.namelist()[0])
        first=raw.split(b"\n",1)[0]
        hdr = 0 if first[:1].isalpha() else None
        d=pd.read_csv(io.BytesIO(raw),header=hdr)
        dfs.append(d)
    return dfs
def klines(sym, tf, market):
    pat=f"data__{market}__monthly__klines__{sym}__{tf}__*.zip"
    dfs=load(pat); out=[]
    for d in dfs:
        d=d.iloc[:,:11]; d.columns=["t","open","high","low","close","volume","ct","qv","n","tbb","tbq"]
        out.append(d)
    d=pd.concat(out); t=d.t.astype("int64")
    t=np.where(t>1e14, t//1000, t)
    d["date"]=pd.to_datetime(t,unit="ms",utc=True)
    d=d.drop_duplicates("date").sort_values("date").set_index("date")
    return d[["open","high","low","close","volume","qv","n","tbq"]].astype(float)
syms=["BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","DOGEUSDT","BNBUSDT","ADAUSDT","AVAXUSDT","LINKUSDT","LTCUSDT"]
for s in syms:
    klines(s,"5m","spot").to_parquet(O+f"{s}_5m.parquet")
for s in ["BTCUSDT","ETHUSDT"]:
    klines(s,"1m","spot").to_parquet(O+f"{s}_1m.parquet")
for s in ["BTCUSDT","ETHUSDT","SOLUSDT"]:
    klines(s,"5m","futures__um").to_parquet(O+f"{s}_perp_5m.parquet")
fr=[]
for s in syms:
    dfs=load(f"data__futures__um__monthly__fundingRate__{s}__*.zip")
    d=pd.concat(dfs); d.columns=[c.strip() for c in d.columns]
    d["sym"]=s; fr.append(d)
fr=pd.concat(fr); print(fr.head()); fr.to_parquet(O+"funding.parquet")
for s in syms[:2]:
    d=pd.read_parquet(O+f"{s}_5m.parquet"); print(s,d.index[0],d.index[-1],len(d), d.close.iloc[-1])
