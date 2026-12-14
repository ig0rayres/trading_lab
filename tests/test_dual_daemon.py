import os
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import dual_daemon


class DualDaemonOutputTests(unittest.TestCase):
    def test_day_run_gets_explicit_output_and_day_symbols(self):
        ny_when = datetime(2026, 10, 27, 11, 0, tzinfo=ZoneInfo('America/New_York'))
        captured: dict = {}

        def fake_day_run(symbols, output=None, **_kw):
            captured['symbols'] = symbols
            captured['output'] = output
            return {'health': 'OK_RESEARCH_ONLY', 'candidates': []}

        def fake_swing_run(*_a, **_k):
            return {'health': 'OK_RESEARCH_ONLY'}

        sleeps = 0

        def fake_sleep(_sec):
            nonlocal sleeps
            sleeps += 1
            if sleeps >= 1:
                raise SystemExit(0)

        env = {
            'LIVE_TRADING_ENABLED': 'false',
            'DASHBOARD_ROOT': '/tmp/tl-dual-test-reports',
            'DAY_SYMBOLS': 'AAPL,MSFT',
        }
        argv = ['dual_daemon.py', '--interval-minutes', '15']
        with patch.object(dual_daemon, 'day_run', side_effect=fake_day_run):
            with patch.object(dual_daemon, 'swing_run', side_effect=fake_swing_run):
                with patch.object(dual_daemon.time, 'sleep', side_effect=fake_sleep):
                    with patch.object(dual_daemon, 'datetime') as mock_dt:
                        mock_dt.now.return_value = ny_when
                        with patch.object(dual_daemon.time, 'monotonic', return_value=10_000):
                            with patch.dict(os.environ, env, clear=False):
                                with patch.object(sys, 'argv', argv):
                                    with self.assertRaises(SystemExit):
                                        dual_daemon.main()
                        mock_dt.now.assert_called()
        self.assertEqual(captured['symbols'], ['AAPL', 'MSFT'])
        out = captured.get('output') or ''
        self.assertTrue(out.endswith('day/dual-daemon.json'))
        self.assertNotIn('day/latest.json', out)