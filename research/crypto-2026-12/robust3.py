import pandas as pd, numpy as np
from eng import *
from search import fam_maker
from robust import go
for sl in [0,0.05,0.08,0.12]:
    p=dict(off=0.025,tp=0.01,sl=sl,tmax=48,trend=0,dip=0)
    tr=go(fam_maker,"5min",p); sm=summarize(tr,nsyms=10,costs=(0.001,))
    print("sl",sl,{k:{a:round(float(v),3) for a,v in sm[k].items() if a in('per_day','gross_bps','win_gross','cagr@0.10','dd@0.10')} for k in sm})
# BTC+ETH only and perps-like cost
p=dict(off=0.025,tp=0.01,sl=0,tmax=48,trend=0,dip=0)
for syms in (["BTCUSDT","ETHUSDT"],["BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","DOGEUSDT"]):
    tr=go(fam_maker,"5min",p,syms=syms); sm=summarize(tr,nsyms=len(syms),costs=(0.001,))
    print(syms,{k:{a:round(float(v),3) for a,v in sm[k].items() if a in('per_day','gross_bps','win_gross','cagr@0.10','dd@0.10')} for k in sm})
