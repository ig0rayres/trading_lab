"""Optional TimesFM (google-research/timesfm) context for evolution daily — research-only."""
from __future__ import annotations

import os
from typing import Any, Callable

RESEARCH_LABEL = 'research_tip'


def _env_enabled() -> bool:
    return os.environ.get('TIMESFM_ENABLED', '').strip().lower() in ('1', 'true', 'yes')


def env_checkpoint() -> str | None:
    if not _env_enabled():
        return None
    return (os.environ.get('TIMESFM_CHECKPOINT') or '').strip() or None


def env_horizon() -> int:
    try:
        return int(os.environ.get('TIMESFM_HORIZON', '8'))
    except ValueError:
        return 8


def _unavailable(*, note: str = '') -> dict[str, Any]:
    block: dict[str, Any] = {'timesfm_status': 'UNAVAILABLE', 'tips': []}
    if note:
        block['note'] = note
    return block


_MODEL_CACHE: dict[str, Any] = {}
_MAX_HORIZON = 256


def _load_model(checkpoint: str):
    model = _MODEL_CACHE.get(checkpoint)
    if model is not None:
        return model
    import timesfm  # type: ignore

    model = timesfm.TimesFM_2p5_200M_torch.from_pretrained(checkpoint)
    model.compile(
        timesfm.ForecastConfig(
            max_context=1024,
            max_horizon=_MAX_HORIZON,
            normalize_inputs=True,
            use_continuous_quantile_head=True,
            force_flip_invariance=True,
            infer_is_positive=True,
            fix_quantile_crossing=True,
        )
    )
    _MODEL_CACHE[checkpoint] = model
    return model


def forecast_many(
    series: list[list[float]],
    *,
    horizon: int,
    checkpoint: str,
) -> list[dict[str, Any]] | None:
    """Point + 10th/90th quantile paths per series from official TimesFM 2.5 torch; None if unavailable."""
    if not series or horizon < 1 or horizon > _MAX_HORIZON:
        return None
    try:
        import numpy as np

        model = _load_model(checkpoint)
        point, quantiles = model.forecast(
            horizon=horizon,
            inputs=[np.asarray(s, dtype=np.float32) for s in series],
        )
        point = np.asarray(point)
        quantiles = np.asarray(quantiles)
    except Exception:
        return None
    out = []
    for i in range(len(series)):
        # quantile axis: index 0 = mean, 1..9 = 10th..90th percentile
        out.append({
            'point': [float(x) for x in point[i]],
            'q10': [float(x) for x in quantiles[i, :, 1]],
            'q90': [float(x) for x in quantiles[i, :, 9]],
        })
    return out


def run_timesfm_forecast(
    context_values: list[float],
    *,
    horizon: int = 8,
    checkpoint: str,
) -> dict[str, Any]:
    """Invoke official TimesFM when installed and configured. Never raises to callers."""
    if not context_values:
        return {}
    paths = forecast_many([list(context_values)], horizon=horizon, checkpoint=checkpoint)
    if not paths:
        return {}
    return {'model_id': checkpoint, 'horizon': horizon, **paths[0]}


def build_timesfm_block(
    *,
    day: str,
    context_values: list[float] | None = None,
    forecast_runner: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Return labeled research tips or UNAVAILABLE — never fabricate forecast numbers."""
    if not _env_enabled():
        return _unavailable(note='TIMESFM_ENABLED off')
    checkpoint = (os.environ.get('TIMESFM_CHECKPOINT') or '').strip()
    if not checkpoint:
        return _unavailable(note='TIMESFM_CHECKPOINT unset')
    runner = forecast_runner or run_timesfm_forecast
    series = list(context_values or [])
    if len(series) < 4:
        return _unavailable(note='insufficient_context_series')
    meta = runner(series, horizon=env_horizon(), checkpoint=checkpoint)
    if not meta:
        return _unavailable(note='runtime_unavailable')
    tip = {
        'label': RESEARCH_LABEL,
        'kind': 'timesfm_context',
        'summary': (
            f'TimesFM research context for {day}: model {meta.get("model_id", checkpoint)} '
            f'(horizon={meta.get("horizon", "n/a")}); not an order authorization.'
        ),
        'execution_authorized': False,
        'paper_allowed': False,
        'orders_sent': 0,
    }
    return {
        'timesfm_status': 'OK',
        'tips': [tip],
        'metadata': {k: v for k, v in meta.items() if k != 'forecast'},
    }