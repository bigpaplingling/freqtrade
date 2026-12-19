import itertools, sys, json, numpy as np, pandas as pd, time
from eng import *

fund = pd.read_parquet(D + "funding.parquet")
fund["t"] = pd.to_datetime(fund.calc_time, unit="ms", utc=True).dt.floor("h")

def sma(x, n): return pd.Series(x).rolling(n).mean().values
def std(x, n): return pd.Series(x).rolling(n).std().values

def fam_rsi(d, p):
    c = d.close.values; r = rsi(c, p["n"])
    e = r < p["lo"]
    if p["trend"]:
        e &= c > sma(c, p["trend"])
    x = r > p["hi"]
    return e, x, 1, 0.0, p["sl"], p["tmax"], 0.0

def fam_z(d, p):
    c = d.close.values; m = sma(c, p["n"]); s = std(c, p["n"]); z = (c - m) / s
    e = z < -p["k"]; x = z > p["xz"]
    return e, x, 1, 0.0, p["sl"], p["tmax"], 0.0

def fam_scalp(d, p):
    # small fixed take-profit after a sharp drop; stop wider than target
    c = d.close.values; ret = c / np.roll(c, p["lb"]) - 1
    vol = pd.Series(np.diff(np.log(c), prepend=np.log(c[0]))).rolling(288).std().values * np.sqrt(p["lb"])
    e = ret < -p["k"] * vol
    return e, np.zeros(len(c), bool), 1, p["tp"], p["sl"], p["tmax"], 0.0

def fam_maker(d, p):
    # resting limit buy below close each bar (maker), take profit as limit, time stop
    c = d.close.values
    e = np.ones(len(c), bool)
    if p["trend"]:
        e &= c > sma(c, p["trend"])
    if p["dip"]:
        e &= c < sma(c, p["dip"])
    return e, np.zeros(len(c), bool), 1, p["tp"], p["sl"], p["tmax"], p["off"]

def fam_break(d, p):
    c = d.close.values; hh = pd.Series(d.high.values).rolling(p["n"]).max().shift(1).values
    ll = pd.Series(d.low.values).rolling(p["x"]).min().shift(1).values
    e = c > hh; x = c < ll
    return e, x, 1, 0.0, p["sl"], p["tmax"], 0.0

def fam_trend(d, p):
    c = d.close.values; m = sma(c, p["n"])
    e = (c > m) & (np.roll(c, 1) <= np.roll(m, 1)); x = c < m
    return e, x, 1, 0.0, 0.0, 0, 0.0

def fam_hour(d, p):
    # long for `len` hours starting at UTC hour h0 (signal on the prior bar's close)
    hr = d.index.hour.values
    e = hr == (p["h0"] - 1) % 24
    return e, np.zeros(len(d), bool), 1, 0.0, 0.0, p["len"], 0.0

def fam_funding(d, p, sym):
    # contrarian on crowded funding: long after funding <= lo (shorts crowded), exit after hold
    f = fund[fund.sym == sym].set_index("t").last_funding_rate
    f = f[~f.index.duplicated()].reindex(d.index, method="ffill").values
    e = f <= p["lo"]
    return e, np.zeros(len(d), bool), 1, 0.0, p["sl"], p["tmax"], 0.0

FAMS = {
 "rsi": (fam_rsi, ["5min","15min","1h","4h","1D"], dict(n=[2,3,6], lo=[5,10,20,30], hi=[50,70], trend=[0,200], sl=[0,0.05,0.15], tmax=[0,24])),
 "zrev": (fam_z, ["5min","15min","1h","4h"], dict(n=[20,50], k=[2,2.5,3], xz=[0], sl=[0,0.05], tmax=[12,48])),
 "scalp": (fam_scalp, ["1min5","5min"], dict(lb=[1,3,6], k=[2,3,4], tp=[0.003,0.006,0.01], sl=[0.01,0.02], tmax=[12,48])),
 "maker": (fam_maker, ["5min","15min","1h"], dict(off=[0.003,0.006,0.01,0.02], tp=[0.003,0.006,0.01,0.02], sl=[0,0.03], tmax=[12,48], trend=[0,200], dip=[0,20])),
 "break": (fam_break, ["15min","1h","4h","1D"], dict(n=[20,55], x=[10,20], sl=[0,0.05], tmax=[0])),
 "trend": (fam_trend, ["1h","4h","1D"], dict(n=[20,50,100,200])),
 "hour": (fam_hour, ["1h"], dict(h0=list(range(24)), len=[1,2,4,8])),
 "funding": (fam_funding, ["1h"], dict(lo=[-0.0001,-0.0003,0.0], sl=[0,0.1], tmax=[8,24,72])),
}

def run_family(name, syms=SYMS):
    fn, tfs, grid = FAMS[name]
    keys = list(grid); rows = []; alltr = {}
    for tf in tfs:
        tfx, src = ("5min", "5m") if tf != "1min5" else ("1min", "1m")
        ss = syms if tf != "1min5" else ["BTCUSDT", "ETHUSDT"]
        data = {s: bars(s, tf if tf != "1min5" else "1min", src if tf != "1min5" else "1m") for s in ss}
        for vals in itertools.product(*[grid[k] for k in keys]):
            p = dict(zip(keys, vals))
            if name == "rsi" and p["tmax"] == 0 and p["hi"] == 50 and False: continue
            trs = []
            for s, d in data.items():
                o, h, l, c = (d[k].values for k in ("open","high","low","close"))
                sig = fn(d, p, s) if name == "funding" else fn(d, p)
                e, x, side, tp, sl, tmax, off = sig
                ei, xi, r = run(o, h, l, c, np.asarray(e, bool), np.asarray(x, bool), side, tp, sl, tmax, off)
                trs.append(trades_df(d, ei, xi, r, s))
            tr = pd.concat(trs)
            sm = summarize(tr, nsyms=len(ss))
            row = {"family": name, "tf": tf, **p}
            for per in ("IS", "OOS"):
                for k2, v in sm[per].items(): row[f"{per}_{k2}"] = v
            rows.append(row)
    return pd.DataFrame(rows)

if __name__ == "__main__":
    fams = sys.argv[1:] or list(FAMS)
    for f in fams:
        t0 = time.time(); df = run_family(f)
        df.to_csv(f"/home/user/results/{f}.csv", index=False)
        print(f, len(df), "variants", round(time.time() - t0), "s", flush=True)
