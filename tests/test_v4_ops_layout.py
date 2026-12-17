import subprocess
import unittest
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]


class V4OpsLayoutTests(unittest.TestCase):
    def test_run_sh_exposes_v4_ops_command(self):
        run_sh = _REPO / 'scripts' / 'run.sh'
        if not run_sh.is_file():
            self.skipTest('run.sh missing')
        text = run_sh.read_text(encoding='utf-8')
        self.assertIn('v4-ops)', text)

    def test_ops_main_supervises_dashboard(self):
        ops = _REPO / 'scripts' / 'v4_ops_main.sh'
        if not ops.is_file():
            self.skipTest('v4_ops_main.sh missing')
        body = ops.read_text(encoding='utf-8')
        self.assertIn('v4-dashboard', body)
        self.assertIn('v4-scheduler', body)
        self.assertIn('DASHBOARD_AUTOSTART', body)
        self.assertIn('tv-worker', body)
        self.assertIn('TV_WORKER_AUTOSTART', body)
        self.assertIn('TV_WORKER_INTERVAL_SEC', body)
        self.assertIn('evolution-daily', body)
        self.assertIn('EVOLUTION_DAILY_AUTOSTART', body)
        self.assertIn('EVOLUTION_DAILY_INTERVAL_SEC', body)
        self.assertIn('PLATFORM_HEALTH_AUTOSTART', body)
        self.assertIn('platform_health.py', body)

    def test_timesfm_scan_supervisor_when_enabled(self):
        ops = _REPO / 'scripts' / 'v4_ops_main.sh'
        if not ops.is_file():
            self.skipTest('v4_ops_main.sh missing')
        body = ops.read_text(encoding='utf-8')
        self.assertIn('timesfm-scan', body)
        self.assertIn('timesfm-enqueue', body)
        self.assertIn('TIMESFM_SCAN_INTERVAL_SEC', body)
        self.assertIn('TIMESFM_ENABLED', body)

    def test_run_sh_exposes_timesfm_commands(self):
        run_sh = _REPO / 'scripts' / 'run.sh'
        if not run_sh.is_file():
            self.skipTest('run.sh missing')
        text = run_sh.read_text(encoding='utf-8')
        self.assertIn('timesfm-scan)', text)
        self.assertIn('timesfm-enqueue)', text)

    def test_worker_supervisor_does_not_replace_scheduler_exec(self):
        ops = _REPO / 'scripts' / 'v4_ops_main.sh'
        if not ops.is_file():
            self.skipTest('v4_ops_main.sh missing')
        lines = ops.read_text(encoding='utf-8').splitlines()
        exec_lines = [ln for ln in lines if ln.startswith('exec ')]
        self.assertEqual(len(exec_lines), 1)
        self.assertIn('v4-scheduler', exec_lines[0])
        worker_lines = [ln for ln in lines if 'tv-worker' in ln]
        self.assertTrue(any('|| true' in ln for ln in worker_lines))
        evolution_lines = [ln for ln in lines if 'evolution-daily' in ln]
        self.assertTrue(any('|| true' in ln for ln in evolution_lines))

    def test_day_radar_supervisor_wiring(self):
        ops = _REPO / 'scripts' / 'v4_ops_main.sh'
        if not ops.is_file():
            self.skipTest('v4_ops_main.sh missing')
        body = ops.read_text(encoding='utf-8')
        self.assertIn('day-radar', body)
        self.assertIn('DAY_RADAR_AUTOSTART', body)
        self.assertIn('DAY_RADAR_INTERVAL_SEC', body)
        self.assertIn('day/latest.json', body)
        lines = body.splitlines()
        radar_lines = [ln for ln in lines if 'day-radar' in ln]
        self.assertTrue(any('|| true' in ln for ln in radar_lines))
        exec_lines = [ln for ln in lines if ln.startswith('exec ')]
        self.assertEqual(len(exec_lines), 1)
        self.assertIn('v4-scheduler', exec_lines[0])

    def test_day_radar_interval_non_numeric_and_zero_use_900(self):
        ops = _REPO / 'scripts' / 'v4_ops_main.sh'
        if not ops.is_file():
            self.skipTest('v4_ops_main.sh missing')
        body = ops.read_text(encoding='utf-8')
        lines = body.splitlines()
        snippet_lines: list[str] = []
        depth = 0
        started = False
        for line in lines:
            if line.startswith('_day_radar_interval_sec()'):
                started = True
            if started:
                snippet_lines.append(line)
                depth += line.count('{') - line.count('}')
                if depth == 0 and line.strip() == '}':
                    break
        snippet = '\n'.join(snippet_lines)
        self.assertTrue(snippet_lines)
        cases = [('abc', '900'), ('0', '900'), ('600', '600')]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                proc = subprocess.run(
                    ['bash', '-c', f'{snippet}; _day_radar_interval_sec'],
                    env={'DAY_RADAR_INTERVAL_SEC': raw},
                    capture_output=True,
                    text=True,
                    check=True,
                )
                self.assertEqual(proc.stdout.strip(), expected)
        proc_default = subprocess.run(
            ['bash', '-c', f'{snippet}; _day_radar_interval_sec'],
            env={},
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(proc_default.stdout.strip(), '900')

    def test_dockerfile_default_is_v4_ops(self):
        dockerfile = _REPO / 'Dockerfile'
        if not dockerfile.is_file():
            self.skipTest('Dockerfile missing')
        docker = dockerfile.read_text(encoding='utf-8')
        self.assertIn('CMD ["v4-ops"', docker)

    def _health_supervisor_snippet(self, body: str) -> str:
        lines = body.splitlines()
        snippet_lines: list[str] = []
        depth = 0
        started = False
        for line in lines:
            if line.startswith('_health_supervisor()'):
                started = True
            if started:
                snippet_lines.append(line)
                depth += line.count('{') - line.count('}')
                if depth == 0 and started and line.strip() == '}' and len(snippet_lines) > 1:
                    break
        return '\n'.join(snippet_lines)

    def test_health_supervisor_refreshes_paper_audit_each_loop(self):
        ops = _REPO / 'scripts' / 'v4_ops_main.sh'
        if not ops.is_file():
            self.skipTest('v4_ops_main.sh missing')
        body = ops.read_text(encoding='utf-8')
        snippet = self._health_supervisor_snippet(body)
        self.assertTrue(snippet.splitlines())
        self.assertIn('PLATFORM_HEALTH_INTERVAL_SEC', snippet)
        self.assertNotIn('PAPER_AUDIT_INTERVAL', body)
        audit_lines = [ln for ln in snippet.splitlines() if 'paper-audit' in ln]
        self.assertEqual(len(audit_lines), 1)
        self.assertIn('|| true', audit_lines[0])
        self.assertIn('paper/paper-audit.json', audit_lines[0])
        self.assertIn('--output', audit_lines[0])

    def test_v4_ops_main_shell_syntax(self):
        ops = _REPO / 'scripts' / 'v4_ops_main.sh'
        if not ops.is_file():
            self.skipTest('v4_ops_main.sh missing')
        subprocess.run(['sh', '-n', str(ops)], check=True)


if __name__ == '__main__':
    unittest.main()