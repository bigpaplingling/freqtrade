"""Bar-based backtest engine for the crypto strategy search.

Conventions
- Signals are computed on bar close; market entries fill at the NEXT bar's open.
- Exits: take-profit / stop on next bars' high/low (stop wins if both hit in one bar),
  exit signal at close -> fills next open, time stop -> next open.
- Limit (maker) entries: limit placed at close*(1-d) for the next bar only; filled
  only if that bar's low trades strictly BELOW the limit (queue-position haircut).
- Returns are gross per trade; costs are applied per round trip afterwards so the
  same run can be priced under several venue cost scenarios.
"""
import numpy as np, pandas as pd
from numba import njit

D = "/home/user/data/"
SYMS = ["BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","DOGEUSDT","BNBUSDT","ADAUSDT","AVAXUSDT","LINKUSDT","LTCUSDT"]
IS_END = pd.Timestamp("2024-01-01", tz="UTC")

_cache = {}
def bars(sym, tf="5min", src="5m"):
    k = (sym, tf, src)
    if k in _cache: return _cache[k]
    d = pd.read_parquet(D + f"{sym}_{src}.parquet")
    if tf not in ("5min", "1min"):
        d = d.resample(tf, label="left", closed="left").agg(
            {"open":"first","high":"max","low":"min","close":"last","volume":"sum","qv":"sum"}).dropna()
    _cache[k] = d
    return d

@njit(cache=True)
def run(o, h, l, c, entry, exitsig, side, tp, sl, tmax, limit_off):
    """side=+1 long, -1 short. tp/sl as fractions (0=off). tmax bars (0=off).
    limit_off>0 => entry is a limit at c*(1-side*limit_off) on next bar.
    Returns arrays entry_idx, exit_idx, gross_ret."""
    n = len(c)
    ei = np.empty(n, np.int64); xi = np.empty(n, np.int64); r = np.empty(n)
    k = 0; i = 0
    while i < n - 2:
        if not entry[i]:
            i += 1; continue
        j = i + 1
        if limit_off > 0:
            lim = c[i] * (1 - side * limit_off)
            if side == 1:
                if not (l[j] < lim): i += 1; continue
                px = min(lim, o[j])
            else:
                if not (h[j] > lim): i += 1; continue
                px = max(lim, o[j])
        else:
            px = o[j]
        # walk forward
        out = -1.0; m = j
        first = True
        while m < n:
            # intrabar exits (on entry bar only stop/tp after fill; pessimistic: check stop first)
            if sl > 0:
                sp = px * (1 - side * sl)
                if (side == 1 and l[m] <= sp) or (side == -1 and h[m] >= sp):
                    # gap through stop fills at open if open already beyond
                    if not first and ((side == 1 and o[m] < sp) or (side == -1 and o[m] > sp)):
                        out = o[m]
                    else:
                        out = sp
                    break
            if tp > 0 and not (first and limit_off > 0):
                tpp = px * (1 + side * tp)
                if (side == 1 and h[m] > tpp) or (side == -1 and l[m] < tpp):
                    if not first and ((side == 1 and o[m] > tpp) or (side == -1 and o[m] < tpp)):
                        out = o[m]
                    else:
                        out = tpp
                    break
            first = False
            if m + 1 >= n: out = c[m]; break
            if exitsig[m] or (tmax > 0 and m - j + 1 >= tmax):
                out = o[m + 1]; m = m + 1; break
            m += 1
        ei[k] = j; xi[k] = m; r[k] = side * (out / px - 1.0); k += 1
        i = m + 1 if m > i else i + 1
    return ei[:k], xi[:k], r[:k]

def rsi(c, n):
    d = np.diff(c, prepend=c[0])
    up = pd.Series(np.clip(d, 0, None)).ewm(alpha=1/n, adjust=False).mean().values
    dn = pd.Series(np.clip(-d, 0, None)).ewm(alpha=1/n, adjust=False).mean().values
    return 100 - 100 / (1 + up / np.maximum(dn, 1e-12))

def trades_df(d, ei, xi, r, sym):
    return pd.DataFrame({"sym": sym, "t_in": d.index[ei], "t_out": d.index[np.minimum(xi, len(d)-1)],
                         "bars": xi - ei, "gross": r})

def summarize(tr, costs=(0.001, 0.002, 0.005, 0.012), nsyms=1, span=None):
    """Per-trade stats and a simple equal-slot portfolio: capital split into nsyms slots,
    each trade compounds its slot. Returns dict per period (IS/OOS)."""
    out = {}
    for per, m in (("IS", tr.t_in < IS_END), ("OOS", tr.t_in >= IS_END)):
        t = tr[m]
        if span is None:
            days = (pd.Timestamp("2024-01-01", tz="UTC") - pd.Timestamp("2021-01-01", tz="UTC")).days if per == "IS" else \
                   (pd.Timestamp("2026-12-01", tz="UTC") - pd.Timestamp("2024-01-01", tz="UTC")).days
        res = {"trades": len(t), "per_day": len(t) / days, "gross_bps": 1e4 * t.gross.mean() if len(t) else np.nan,
               "win_gross": (t.gross > 0).mean() if len(t) else np.nan,
               "med_hold_h": (t.t_out - t.t_in).dt.total_seconds().median() / 3600 if len(t) else np.nan}
        for cst in costs:
            net = t.gross - cst
            # daily portfolio return: each trade contributes net/nsyms on exit day
            if len(t):
                dr = (net / nsyms).groupby(t.t_out.dt.floor("D")).sum()
                idx = pd.date_range(dr.index.min(), dr.index.max(), freq="D")
                dr = dr.reindex(idx, fill_value=0.0)
                eq = (1 + dr).cumprod()
                yrs = days / 365.25
                cagr = eq.iloc[-1] ** (1 / yrs) - 1 if eq.iloc[-1] > 0 else -1
                dd = (eq / eq.cummax() - 1).min()
            else:
                cagr = dd = np.nan
            res[f"cagr@{cst*100:.2f}"] = cagr; res[f"dd@{cst*100:.2f}"] = dd
        out[per] = res
    return out
