"""Panel build stamp (app git SHA), distinct from vendor UPSTREAM_COMMIT."""
from __future__ import annotations

import os
from pathlib import Path


def resolve_app_git_sha() -> str:
    raw = os.environ.get('APP_GIT_SHA', '').strip()
    if raw and raw.lower() != 'unknown':
        return raw
    root = Path(os.environ.get('DASHBOARD_ROOT', '/app/reports'))
    candidates = (
        Path('/app/BUILD_SHA'),
        root / 'intelligence' / 'deploy_git_sha.txt',
    )
    for path in candidates:
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding='utf-8').strip()
        except OSError:
            continue
        if text:
            return text[:64]
    return 'unknown'