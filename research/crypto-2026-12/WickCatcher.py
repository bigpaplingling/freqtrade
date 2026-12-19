"""WickCatcher: rest a limit buy a fixed % below price every 5m candle; sell at a small
take-profit (ROI) or after a time stop. Research strategy, not for live use."""
from datetime import datetime, timedelta
from pandas import DataFrame
from freqtrade.strategy import IStrategy

class WickCatcher(IStrategy):
    INTERFACE_VERSION = 3
    timeframe = "5m"
    can_short = False
    offset = 0.025          # limit price below the reference price
    minimal_roi = {"0": 0.01}
    stoploss = -0.99        # no stop; the time stop limits holding
    hold_minutes = 240
    process_only_new_candles = True
    use_exit_signal = True   # needed: custom_exit (time stop) only runs when exit signals are on
    startup_candle_count = 0
    order_types = {"entry": "limit", "exit": "limit", "stoploss": "market", "stoploss_on_exchange": False}
    unfilledtimeout = {"entry": 4, "exit": 60, "unit": "minutes", "exit_timeout_count": 0}

    def populate_indicators(self, df: DataFrame, metadata: dict) -> DataFrame:
        return df

    def populate_entry_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        df["enter_long"] = 1
        return df

    def populate_exit_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        df["exit_long"] = 0
        return df

    def custom_entry_price(self, pair, trade, current_time, proposed_rate, entry_tag, side, **kwargs) -> float:
        return proposed_rate * (1 - self.offset)

    def custom_exit(self, pair, trade, current_time, current_rate, current_profit, **kwargs):
        if current_time - trade.open_date_utc >= timedelta(minutes=self.hold_minutes):
            return "time_stop"
        return None
