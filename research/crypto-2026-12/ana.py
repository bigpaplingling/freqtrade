import pandas as pd, sys, numpy as np
pd.set_option('display.width',250); pd.set_option('display.max_columns',40)
for f in sys.argv[1:]:
    d=pd.read_csv(f"/home/user/results/{f}.csv")
    d=d[d.IS_trades>=30]
    print(f"== {f}: {len(d)} variants; OOS gross>20bps: {(d.OOS_gross_bps>20).sum()}, >50bps: {(d.OOS_gross_bps>50).sum()}, >180bps: {(d.OOS_gross_bps>180).sum()}")
    print("   corr(IS gross, OOS gross) =", round(d.IS_gross_bps.corr(d.OOS_gross_bps),2))
    keep=[c for c in d.columns if not c.startswith(("IS_dd","IS_cagr@0.10","IS_cagr@0.50","IS_cagr@1.20","OOS_cagr@0.50","OOS_dd@0.50","OOS_dd@0.10","IS_med","IS_win"))]
    for crit in ["IS_cagr@0.20","IS_cagr@0.10"]:
        print(" top by",crit); print(d.sort_values(crit,ascending=False)[keep].head(6).round(3).to_string(index=False))
