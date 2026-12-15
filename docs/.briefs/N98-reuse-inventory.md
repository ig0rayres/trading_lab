# N98.0 — Git First reuse inventory

Task: N98.0 (`docs/ROADMAP.md` § Onda N98). Branch: `feat/zigzag-structure`. READ-ONLY inventory; no code changes.

Verified: 2026-12-14

## 1. Pins

| Ref | SHA | Path / command |
|-----|-----|----------------|
| `origin/main` (trading-lab) | `89b739d90f2e25268b33b74b747aff265c6a7446` | `git -C /home/igor/cursor/trading-lab rev-parse origin/main` |
| day-trader-skill vendor | `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd` | `git -C /home/igor/cursor/trading-lab/vendor/day-trader-skill rev-parse HEAD` |

Matches ROADMAP expected vendor pin `3d0f4ef`.

## 2. Upstream search (structure / swings)

Scope: `/home/igor/cursor/trading-lab/vendor/day-trader-skill`, Python only (`.md` excluded).

```text
rg -i --glob '*.py' 'swing|pivot|zigzag|fractal|resistance|support' …/day-trader-skill
→ 0 matches
```

**Result:** no upstream implementation of swing pivots, ZigZag, fractal swings, or support/resistance levels.

**Related (not swing detection):** OHLC `high`/`low` on bars; **opening range** `or_high` / `or_low` in `trader-entry/entry.py`, `trader-exit/exit.py`, `trader-scanner/scan.py` (ORB breakout, not historical swing structure). `atr_of` in `trader-exit/exit.py:469`.

## 3. Trading-lab reuse inventory

| Area | Location | Role | Decision | Rationale |
|------|----------|------|----------|-----------|
| Fractal swings | `src/structural_levels.py:31-36,86-105,243-278,281-297` | `pivot_bars` symmetric window; confirmed highs/lows → stop/target + ATR buffer | **reuse** | Core detector for tickets today; extend params after N98.2/D1 |
| ZigZag swings | `src/structural_levels.py:39-61,64-83,197-228` | ATR-scaled `threshold` pivots → same stop/target geometry | **adapt** | Implemented + fixture tests; **not** called from `compose_structural_levels` yet (N98.3) |
| ATR | `src/original.py:14,31-57`; vendor `trader-exit/exit.py:469-471` | `load_original().exit.atr_of` on session bars | **reuse** | Single ATR source; zigzag threshold = `atr_k * atr` needs explicit params |
| Exit plan (long) | vendor `exit.py:234-248,251-262,270+`; lab `src/timesfm_scan.py:119-134,204-223,361-376` | `parse_stop` / `parse_target` / `compute` round cents, min risk, R targets | **reuse** | Structural raw prices → `price:X` + `NR`/`price:Y` in compose path |
| Short exits | `src/short_size.py:28-60,63-83` | `short_exit_from_prices` mirrors long geometry when vendor is long-only | **reuse** | Used from `timesfm_scan` compose short branch |
| Short sizing | `src/short_size.py:96-127` | Share qty from BRL risk/notional caps | **reuse** | `timesfm_scan.py:1177`, `market_defer.py:211` |
| Market resolution | `src/gate_b_session.py:7-16,66` | `market_from_signal` → `US_EQUITY` / `B3_EQUITY` / `CRYPTO` | **reuse** | Session gates + `tradingview_worker` structural path |
| Structure → ticket | `src/timesfm_scan.py:268-288,291-351` | `compose_structural_levels`: fractal `structure_levels` + band gate + long/short pricing | **adapt** | Wire chosen detector + new `operation_params` keys (N98.3); today only `pivot_bars` fractal |
| Coverage helper | `src/structural_levels.py:108-131` | Replay-oriented validity counts | **reuse** | Input to N98.2 reporting |

Tests (fixture-only today): `tests/test_structural_zigzag.py`; existing fractal structural tests in tree.

## 4. Documented gaps (new work, not duplicate upstream)

1. **N98.1** — Offline replay harness: frozen 1h bars file (hash, out-of-git), no network; small slice → fixture.
2. **N98.2** — Measurement report: fractal vs ZigZag on real bars; grid pivot/M/K; fixture vs real labeled; no pre-picked winner.
3. **N98.3** — After D1: `compose_structural_levels` uses chosen detector; new `operation_params` keys without silent defaults; panel refusal reasons.
4. **N98.4–N98.6** — Per-strategy entry/SL/TP inventory, remove `pct:1` from research level strategies, catalog contract test (`levels_source` / refusal).
5. **N98.7–N98.10** — Short fill evidence, gateway message split, parametrized long/short path tests, non-US short adapter matrix (read-only).
6. **N98.11–N98.12** — Native-order blockers doc + operator decision pack (no paper enable in code).

**Explicit non-gaps:** upstream exit/ATR/OR/ORB, lab fractal+zigzag modules, short sizing mirror — reuse/adapt per §3.