import sys, os, urllib.request, concurrent.futures as cf
B="https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/"
OUT="/home/user/data/raw/"
def months(a,b):
    y,m=a
    while (y,m)<=b:
        yield f"{y}-{m:02d}"; m+=1
        if m==13: y+=1; m=1
jobs=[]
syms=["BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","DOGEUSDT","BNBUSDT","ADAUSDT","AVAXUSDT","LINKUSDT","LTCUSDT"]
for s in syms:
    for mo in months((2021,1),(2026,11)):
        jobs.append(f"data/spot/monthly/klines/{s}/5m/{s}-5m-{mo}.zip")
for s in ["BTCUSDT","ETHUSDT"]:
    for mo in months((2022,1),(2026,11)):
        jobs.append(f"data/spot/monthly/klines/{s}/1m/{s}-1m-{mo}.zip")
for s in syms:
    for mo in months((2021,1),(2026,11)):
        jobs.append(f"data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{mo}.zip")
for s in ["BTCUSDT","ETHUSDT","SOLUSDT"]:
    for mo in months((2021,1),(2026,11)):
        jobs.append(f"data/futures/um/monthly/klines/{s}/5m/{s}-5m-{mo}.zip")
def get(k):
    p=OUT+k.replace("/","__")
    if os.path.exists(p): return 0
    try:
        urllib.request.urlretrieve(B+k,p); return 1
    except Exception as e: return str(e)[:40]+" "+k
with cf.ThreadPoolExecutor(16) as ex:
    res=list(ex.map(get,jobs))
print(len(jobs), sum(r==1 for r in res)); print([r for r in res if isinstance(r,str)][:20])
