"""N102 offline unittest fixtures: confirmed US limits and deterministic FX (no network)."""
from __future__ import annotations

from contextlib import contextmanager
from decimal import Decimal
from typing import Any, Iterator
from unittest.mock import patch

from risk_control_flags import TIGHT_DEFAULTS

FX_BRL_PER_USD = Decimal('5')

# Implicit legacy caps at FX=5: 50 BRL risk → $10, 5000 BRL notional → $1000 notional.
US_LIMITS_LEGACY_AT_FX5: dict[str, Any] = {
    'us_capital_cents': 100_000,
    'us_max_risk_per_trade_cents': 1000,
    'us_max_daily_loss_cents': 4000,
    'us_max_weekly_loss_cents': 10_000,
    'us_max_aggregate_risk_cents': 4000,
    'us_prodigy_risk_cents': 400,
}

US_LIMITS_PRODUCTION_AT_FX5: dict[str, Any] = {
    **US_LIMITS_LEGACY_AT_FX5,
    'capital_cents': 500_000,
    'max_risk_per_trade_cents': 5_000,
    'max_daily_loss_cents': 20_000,
    'max_weekly_loss_cents': 50_000,
    'max_aggregate_risk_cents': 20_000,
    'prodigy_risk_cents': 2_000,
    'us_capital_cents': 10_000_000,
    'us_max_risk_per_trade_cents': 100_000,
    'us_max_daily_loss_cents': 400_000,
    'us_max_weekly_loss_cents': 1_000_000,
    'us_max_aggregate_risk_cents': 400_000,
    'us_prodigy_risk_cents': 40_000,
}


def control_flags(*, profile: str = 'legacy', **overrides: Any) -> dict[str, Any]:
    flags = dict(TIGHT_DEFAULTS)
    if profile == 'legacy':
        flags.update(US_LIMITS_LEGACY_AT_FX5)
    elif profile == 'production':
        flags.update(US_LIMITS_PRODUCTION_AT_FX5)
    elif profile == 'none':
        pass
    else:
        raise ValueError(f'unknown n102 profile: {profile!r}')
    flags.update(overrides)
    return flags


def usd_brl_quote_ok(rate: float | Decimal = FX_BRL_PER_USD) -> dict[str, Any]:
    return {
        'status': 'ok',
        'rate': float(rate),
        'as_of_utc': '2026-12-17T12:00:00+00:00',
        'source': 'yahoo',
    }


def resolve_usd_brl_ok(rate: float | Decimal = FX_BRL_PER_USD) -> dict[str, Any]:
    q = usd_brl_quote_ok(rate)
    return {
        'status': 'ok',
        'rate': Decimal(str(q['rate'])),
        'as_of_utc': q['as_of_utc'],
        'source': q['source'],
    }


def resolve_usd_brl_missing() -> dict[str, Any]:
    return {'status': 'FX_MISSING', 'rate': None, 'source': 'yahoo'}


def clear_equity_cache() -> None:
    import operation_params as op  # noqa: PLC0415

    op._EQUITY_CACHE.clear()


_FLAG_MODULES = (
    'risk_control_flags',
    'operation_params',
    'gate_b_risk',
    'signal_paper_runner',
    'c2_demo_ingest',
    'paper_gateway_queue',
    'tradingview_worker',
    'market_defer',
    'timesfm_scan',
    'native_strategy_scan',
)


def _gate_b_config_patch(flags: dict[str, Any]) -> Any:
    import gate_b_risk as gb  # noqa: PLC0415

    original = gb.config_for_fx

    def _wrapped(
        fx: Decimal,
        flag_row: dict[str, Any] | None = None,
        *,
        allow_short: bool = False,
        dashboard_root: Any = None,
        env: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        merged = flags if flag_row is None else flag_row
        return original(
            fx,
            merged,
            allow_short=allow_short,
            dashboard_root=dashboard_root,
            env=env,
        )

    return patch.object(gb, 'config_for_fx', side_effect=_wrapped)


def _flag_patchers(flags: dict[str, Any], equity_usd: float | None) -> list[Any]:
    patchers: list[Any] = []
    for mod in _FLAG_MODULES:
        patchers.append(
            patch(f'{mod}.fetch_control_flags', return_value=flags, create=True),
        )
    patchers.append(
        patch(
            'operation_params.read_paper_equity_usd',
            return_value=(equity_usd, None if equity_usd is not None else 'OFFLINE'),
        ),
    )
    patchers.append(_gate_b_config_patch(flags))
    return patchers


def _fx_patchers(rate: float | Decimal) -> list[Any]:
    quote = usd_brl_quote_ok(rate)
    resolved = resolve_usd_brl_ok(rate)
    return [
        patch('v4_equity_feed.fetch_usd_brl_quote', return_value=quote),
        patch('paper_audit.resolve_usd_brl', return_value=resolved),
    ]


@contextmanager
def offline_us_limits(
    *,
    profile: str = 'legacy',
    equity_usd: float | None = None,
    fx_rate: float | Decimal = FX_BRL_PER_USD,
    **flag_overrides: Any,
) -> Iterator[dict[str, Any]]:
    clear_equity_cache()
    flags = control_flags(profile=profile, **flag_overrides)
    patchers = _flag_patchers(flags, equity_usd) + _fx_patchers(fx_rate)
    for patcher in patchers:
        patcher.start()
    try:
        yield flags
    finally:
        for patcher in reversed(patchers):
            patcher.stop()
        clear_equity_cache()


def apply_n102_fixtures(
    testcase,
    *,
    profile: str = 'legacy',
    equity_usd: float | None = None,
    fx_rate: float | Decimal = FX_BRL_PER_USD,
    **flag_overrides: Any,
) -> dict[str, Any]:
    cm = offline_us_limits(
        profile=profile,
        equity_usd=equity_usd,
        fx_rate=fx_rate,
        **flag_overrides,
    )
    flags = cm.__enter__()
    testcase.addCleanup(cm.__exit__, None, None, None)
    return flags


def apply_offline_fx(testcase, rate: float | Decimal = FX_BRL_PER_USD) -> None:
    clear_equity_cache()
    for patcher in _fx_patchers(rate):
        patcher.start()
        testcase.addCleanup(patcher.stop)
    testcase.addCleanup(clear_equity_cache)


def us_limits_sql_set() -> tuple[str, tuple[int, ...]]:
    cols = list(US_LIMITS_LEGACY_AT_FX5)
    return ', '.join(f'{col} = %s' for col in cols), tuple(US_LIMITS_LEGACY_AT_FX5[c] for c in cols)


@contextmanager
def offline_fx_missing() -> Iterator[None]:
    patchers = [
        patch('v4_equity_feed.fetch_usd_brl_quote', return_value={'status': 'FX_MISSING', 'source': 'yahoo'}),
        patch('paper_audit.resolve_usd_brl', return_value=resolve_usd_brl_missing()),
    ]
    for patcher in patchers:
        patcher.start()
    try:
        yield
    finally:
        for patcher in reversed(patchers):
            patcher.stop()