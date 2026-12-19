"""Run freqtrade offline: markets are synthesised because exchange APIs are unreachable here."""
import sys
from freqtrade.exchange import exchange as ex
from freqtrade.util.datetime_helpers import dt_ts
SYMS=["BTC","ETH","SOL","XRP","DOGE","BNB","ADA","AVAX","LINK","LTC"]
def mk(b):
    return {"id":f"{b}USDT","symbol":f"{b}/USDT","base":b,"quote":"USDT","baseId":b,"quoteId":"USDT","settle":None,
            "type":"spot","spot":True,"margin":False,"swap":False,"future":False,"option":False,"contract":False,"active":True,
            "linear":None,"inverse":None,"contractSize":None,"taker":0.001,"maker":0.001,"percentage":True,"tierBased":False,
            "precision":{"amount":1e-8,"price":1e-8,"cost":None,"base":1e-8,"quote":1e-8},
            "limits":{"amount":{"min":1e-8,"max":None},"price":{"min":None,"max":None},"cost":{"min":5,"max":None},"leverage":{"min":None,"max":None}},
            "info":{}}
MK={f"{b}/USDT":mk(b) for b in SYMS}
def reload_markets(self, force=False, *, load_leverage_tiers=True):
    self._markets=MK; self._api.markets=MK; self._api.markets_by_id={v["id"]:[v] for v in MK.values()}
    self._api.symbols=list(MK); self._last_markets_refresh=dt_ts()
ex.Exchange.reload_markets=reload_markets
ex.Exchange._load_async_markets=lambda self, reload=False: None
ex.Exchange.validate_timeframes=lambda self, timeframe: None
from freqtrade.main import main
sys.exit(main(sys.argv[1:]))
