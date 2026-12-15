# N100 Git First — reuse inventory

Recorded before Sprint N100 wave-1 implementation (2026-12-15).

## Commit pins

| Source | SHA |
|--------|-----|
| Worktree `front/paper-full-ops` (`paper-full-ops`) | `d20ae7e276a0b06a04b6ebadc7e4d14e99a2df8c` |
| Local vendor `UPSTREAM_DIR` | `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` |
| `git ls-remote` `Jakeschincariol/day-trader-skill` `HEAD` | `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` |

Remote matches the catalog pin (`UPSTREAM_VENDOR_PIN` in `src/strategy_catalog.py`).

## Upstream scanner (`trader-scanner/scan.py` @ pin)

- `rsi(closes, n=14)` — RSI used for setup logic and mean-reversion mirror (70 = 100 − 30).
- `find_setups(closes)` — emits tag `oversold_bounce` when RSI 14 on prior bar was &lt; 30 and last close &gt; previous close.
- `daily_closes` — US equity daily series; session Eastern for incomplete-day discard (N100.5).
- Momentum and Tá Barato formulas are **not** in the vendor checkout (search: zero hits for those strategy names).

## Trading Lab reuse map

| Capability | Location | N100 reuse |
|------------|----------|------------|
| Scanner loader | `src/original.py` — `SCRIPTS['scanner']` currently requires only `orb_hit`; N100.5 adds `rsi`, `find_setups` | extend tuple, no vendor edits |
| Momentum signal + structural stop | `src/lab.py` — `signal(..., strategy=='momentum')`, `momentum_structural_stop` (ZigZag M=2, K=1, `structure_levels_zigzag`, `atr_of` via `original.py`) | N100.3 ticket on same rules |
| Tá Barato shadow screen | `src/market_opportunities.py` — `DROP_RADAR`, `DROP_EXTREME`, `inspect` (SHADOW_ONLY) | N100.4 ticket long via `inspect`; short mirror in-file |
| General structural levels | `src/timesfm_scan.py` — `compose_structural_levels` | N100.4 / N100.5 stop and target |
| Catalog pin / paper locks | `src/strategy_catalog.py` — `UPSTREAM_VENDOR_PIN`, `NEVER_PAPER_KEYS`, `UPSTREAM_FORMULA_BLOCKED_KEYS` | unchanged in wave 1 (N100.6) |

## Decisions

- Do not edit `vendor/day-trader-skill`.
- Load upstream trader-scanner only through `src/original.py`.
- `LIVE_TRADING_ENABLED` remains false.