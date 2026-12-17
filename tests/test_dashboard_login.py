import os
import unittest
from unittest.mock import patch

import dashboard_login as dl


class OperatorPasswordEnvTests(unittest.TestCase):
    def test_missing_password_env_returns_none(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(dl.operator_password_from_env())

    def test_blank_password_env_returns_none(self):
        with patch.dict(os.environ, {'DASHBOARD_OPERATOR_PASSWORD': '   '}, clear=True):
            self.assertIsNone(dl.operator_password_from_env())

    def test_strips_configured_password(self):
        with patch.dict(os.environ, {'DASHBOARD_OPERATOR_PASSWORD': '  x  '}, clear=True):
            self.assertEqual(dl.operator_password_from_env(), 'x')


class VerifyPasswordTests(unittest.TestCase):
    def test_matching_password(self):
        self.assertTrue(dl.verify_operator_password('alpha', 'alpha'))

    def test_wrong_password(self):
        self.assertFalse(dl.verify_operator_password('alpha', 'beta'))

    def test_empty_submitted_never_matches_nonempty_secret(self):
        self.assertFalse(dl.verify_operator_password('', 'beta'))


class LockoutEnvTests(unittest.TestCase):
    def test_lockout_off_when_only_max_attempts(self):
        env = {'DASHBOARD_LOGIN_MAX_ATTEMPTS': '3'}
        self.assertIsNone(dl.lockout_settings_from_env(env))

    def test_lockout_off_when_only_lockout_sec(self):
        env = {'DASHBOARD_LOGIN_LOCKOUT_SEC': '60'}
        self.assertIsNone(dl.lockout_settings_from_env(env))

    def test_lockout_on_when_both_positive_integers(self):
        env = {
            'DASHBOARD_LOGIN_MAX_ATTEMPTS': '2',
            'DASHBOARD_LOGIN_LOCKOUT_SEC': '30',
        }
        self.assertEqual(dl.lockout_settings_from_env(env), (2, 30))

    def test_lockout_off_for_non_positive(self):
        env = {
            'DASHBOARD_LOGIN_MAX_ATTEMPTS': '0',
            'DASHBOARD_LOGIN_LOCKOUT_SEC': '10',
        }
        self.assertIsNone(dl.lockout_settings_from_env(env))


class LoginLockoutStateTests(unittest.TestCase):
    def setUp(self):
        self.clock = [100.0]

        def now():
            return self.clock[0]

        self.state = dl.LoginLockoutState(now_fn=now)

    def test_not_locked_initially(self):
        self.assertFalse(self.state.is_locked('1.2.3.4'))

    def test_locks_after_max_failures_until_expiry(self):
        self.state.register_failure('1.2.3.4', 2, 30)
        self.assertFalse(self.state.is_locked('1.2.3.4'))
        self.state.register_failure('1.2.3.4', 2, 30)
        self.assertTrue(self.state.is_locked('1.2.3.4'))
        self.clock[0] = 130.0
        self.assertFalse(self.state.is_locked('1.2.3.4'))

    def test_clear_resets_failures(self):
        self.state.register_failure('1.2.3.4', 1, 30)
        self.state.clear('1.2.3.4')
        self.state.register_failure('1.2.3.4', 2, 30)
        self.assertFalse(self.state.is_locked('1.2.3.4'))


if __name__ == '__main__':
    unittest.main()