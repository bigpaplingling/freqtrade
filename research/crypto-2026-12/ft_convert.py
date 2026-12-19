import pandas as pd
from eng import SYMS, D
for s in SYMS:
    d=pd.read_parquet(D+f"{s}_5m.parquet").reset_index()[["date","open","high","low","close","volume"]]
    d.to_feather(f"/home/user/ftwork/user_data/data/binance/{s[:-4]}_USDT-5m.feather")
print("ok")
