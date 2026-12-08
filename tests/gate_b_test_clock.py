"""Fixed UTC instant inside US regular session for Gate B worker tests."""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import patch

OPEN_UTC = datetime(2026, 10, 28, 19, 0, tzinfo=timezone.utc)


def evaluate_signed_signal_in_session(*args, **kwargs):
    import gate_b_risk

    kwargs.setdefault('now', OPEN_UTC)
    return gate_b_risk.evaluate_signed_signal(*args, **kwargs)


def patch_worker_gate_b_session():
    return patch(
        'tradingview_worker.evaluate_signed_signal',
        side_effect=evaluate_signed_signal_in_session,
    )