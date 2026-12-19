# Crypto strategy research (2026-12-19)

Research scripts behind `/mnt/project-files/trading/research/2026-12-19-crypto-strategy-research.md`.
Not for live trading.

- `dl.py` / `build.py`: download Binance public klines + funding from the data.binance.vision S3 bucket, build parquet.
- `eng.py`: numba bar backtester (next-open fills, strict limit fills, pessimistic stop/target order).
- `search.py`, `xsec.py`, `bench.py`, `robust*.py`, `ana.py`: variant sweeps, benchmarks, stress tests.
- `WickCatcher.py`, `config.json`, `run_ft.py`, `ft_convert.py`: freqtrade confirmation. `run_ft.py` synthesises
  market metadata because exchange APIs were unreachable from the research box.
