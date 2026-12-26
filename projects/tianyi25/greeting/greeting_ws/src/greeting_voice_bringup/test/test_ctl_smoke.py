"""voice_interaction_ctl.sh unit tests (no hardware or ROS runtime)."""
import os
import stat
import subprocess
import tempfile
import textwrap
import unittest

SCRIPT = os.path.join(
    os.path.dirname(__file__), '..', 'scripts', 'voice_interaction_ctl.sh'
)


def _write_executable(path, content):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(textwrap.dedent(content).lstrip('\n'))
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)


class TestCtlSmoke(unittest.TestCase):
    """Smoke and mock tests for voice_interaction_ctl.sh."""

    def _make_mock_env(self, tmpdir):
        bin_dir = os.path.join(tmpdir, 'bin')
        log_dir = os.path.join(tmpdir, 'logs')
        os.makedirs(bin_dir)
        os.makedirs(log_dir)

        ros_setup = os.path.join(tmpdir, 'ros_setup.bash')
        xos_setup = os.path.join(tmpdir, 'xos_setup.bash')
        for setup_path in (ros_setup, xos_setup):
            with open(setup_path, 'w', encoding='utf-8') as f:
                f.write('# mock setup\n')

        ros2_calls_log = os.path.join(tmpdir, 'ros2_calls.log')

        _write_executable(
            os.path.join(bin_dir, 'systemctl'),
            """
            #!/usr/bin/env bash
            is_user=0
            if [[ "${1:-}" == "--user" ]]; then
              is_user=1
              shift
            fi
            cmd="${1:-}"
            shift || true
            quiet=0
            if [[ "${1:-}" == "-q" ]]; then
              quiet=1
              shift
            fi
            unit="${1:-}"
            if [[ "$cmd" == "is-active" ]]; then
              if [[ " ${MOCK_INACTIVE_UNITS:-} " == *" $unit "* ]]; then
                (( quiet )) || echo "inactive"
                exit 3
              fi
              (( quiet )) || echo "active"
              exit 0
            fi
            if [[ "$cmd" == "stop" ]]; then
              exit 0
            fi
            exit 0
            """,
        )

        _write_executable(
            os.path.join(bin_dir, 'pgrep'),
            """
            #!/usr/bin/env bash
            exit "${MOCK_PGREP_RC:-0}"
            """,
        )

        _write_executable(
            os.path.join(bin_dir, 'ss'),
            """
            #!/usr/bin/env bash
            echo "LISTEN 0 128 0.0.0.0:8000 0.0.0.0:*"
            """,
        )

        _write_executable(
            os.path.join(bin_dir, 'ros2'),
            """
            #!/usr/bin/env bash
            echo "$*" >> "$MOCK_ROS2_LOG"
            if [[ "${1:-}" == "node" && "${2:-}" == "list" ]]; then
              if [[ -n "${MOCK_NODES:-}" ]]; then
                printf '%s\\n' $MOCK_NODES
              fi
              exit 0
            fi
            if [[ "${1:-}" == "service" && "${2:-}" == "list" ]]; then
              if [[ -n "${MOCK_SERVICES:-}" ]]; then
                printf '%s\\n' $MOCK_SERVICES
              fi
              exit 0
            fi
            if [[ "${1:-}" == "service" && "${2:-}" == "call" ]]; then
              echo "response: ${MOCK_SERVICE_RESULT:-success=True}"
              exit "${MOCK_SERVICE_RC:-0}"
            fi
            exit 0
            """,
        )

        env = os.environ.copy()
        env['PATH'] = bin_dir + os.pathsep + env.get('PATH', '')
        env['VOICE_ROS_SETUP'] = ros_setup
        env['VOICE_XOS_SETUP'] = xos_setup
        env['VOICE_ORCH_LOG_DIR'] = log_dir
        env['VOICE_MODE_TIMEOUT_S'] = '5'
        env['MOCK_ROS2_LOG'] = ros2_calls_log
        env['MOCK_NODES'] = (
            '/orchestrator_node /adaptive_tts /audio_aiui /kaiwu_agent'
        )
        env['MOCK_SERVICES'] = '/intelligent_interaction/interactive/state'
        env['MOCK_SERVICE_RESULT'] = 'success=True'
        return env, log_dir, ros2_calls_log

    def _run(self, args, env=None):
        return subprocess.run(
            ['bash', SCRIPT] + args,
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
        )

    def test_script_exists_and_executable_bit(self):
        """Script exists and has the executable bit set."""
        self.assertTrue(os.path.isfile(SCRIPT))
        self.assertTrue(os.access(SCRIPT, os.X_OK))

    def test_usage_error_exit_code_3(self):
        """Missing or invalid subcommands exit with code 3."""
        for args in ([], ['bogus']):
            r = self._run(args)
            self.assertEqual(r.returncode, 3, msg=r.stdout + r.stderr)
            self.assertIn('用法', r.stdout + r.stderr)

    def test_start_success_exit_code_0(self):
        """Start succeeds with exit code 0 when prechecks and service pass."""
        with tempfile.TemporaryDirectory() as tmpdir:
            env, _, ros2_log = self._make_mock_env(tmpdir)
            r = self._run(['start'], env=env)
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
            self.assertIn('[OK]', r.stdout)
            with open(ros2_log, encoding='utf-8') as f:
                self.assertIn("cmd: 'start'", f.read())

    def test_start_precheck_failure_exit_code_1(self):
        """Start reports all precheck failures and exits with code 1."""
        with tempfile.TemporaryDirectory() as tmpdir:
            env, _, _ = self._make_mock_env(tmpdir)
            env['MOCK_INACTIVE_UNITS'] = (
                'intelligent_interaction_adaptive_tts'
            )
            env['MOCK_NODES'] = '/orchestrator_node /adaptive_tts'
            r = self._run(['start'], env=env)
            self.assertEqual(r.returncode, 1, msg=r.stdout + r.stderr)
            output = r.stdout + r.stderr
            self.assertIn('intelligent_interaction_adaptive_tts', output)
            self.assertIn('/audio_aiui', output)
            self.assertGreaterEqual(output.count('[FAIL]'), 3)

    def test_start_service_failure_exit_code_2(self):
        """Start exits with code 2 when the control service fails."""
        with tempfile.TemporaryDirectory() as tmpdir:
            env, _, _ = self._make_mock_env(tmpdir)
            env['MOCK_SERVICE_RESULT'] = 'success=False'
            r = self._run(['start'], env=env)
            self.assertEqual(r.returncode, 2, msg=r.stdout + r.stderr)
            self.assertIn('success=True', r.stderr)

    def test_stop_success_exit_code_0(self):
        """Stop succeeds with exit code 0 and calls cmd='stop'."""
        with tempfile.TemporaryDirectory() as tmpdir:
            env, _, ros2_log = self._make_mock_env(tmpdir)
            r = self._run(['stop'], env=env)
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
            self.assertIn('[OK]', r.stdout)
            with open(ros2_log, encoding='utf-8') as f:
                self.assertIn("cmd: 'stop'", f.read())

    def test_status_resilient_when_services_inactive_and_logs_empty(self):
        """Status exits 0 when services are inactive or logs are empty."""
        with tempfile.TemporaryDirectory() as tmpdir:
            env, log_dir, _ = self._make_mock_env(tmpdir)
            env['MOCK_INACTIVE_UNITS'] = (
                'intelligent_interaction_kaiwu_agent proc_manager'
            )
            # Case A: inactive services + empty log directory
            r = self._run(['status'], env=env)
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
            self.assertIn('inactive', r.stdout)
            self.assertIn('proc_manager', r.stdout)
            self.assertIn('voice_mode', r.stdout)
            self.assertIn('unknown', r.stdout)

            # Case B: log file without matching switch entries
            log1 = os.path.join(log_dir, 'orch1.log')
            with open(log1, 'w', encoding='utf-8') as f:
                f.write('普通运行日志，无切换记录\n')
            r = self._run(['status'], env=env)
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
            self.assertIn('unknown', r.stdout)

            # Case C: start log -> true, newer stop log -> false
            with open(log1, 'a', encoding='utf-8') as f:
                f.write('收到指令: start，开启\n')
            os.utime(log1, (1000, 1000))
            r = self._run(['status'], env=env)
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
            self.assertRegex(r.stdout, r'voice_mode\s+true')

            log2 = os.path.join(log_dir, 'orch2.log')
            with open(log2, 'w', encoding='utf-8') as f:
                f.write('收到指令: stop，关闭\n')
            os.utime(log2, (2000, 2000))
            r = self._run(['status'], env=env)
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
            self.assertRegex(r.stdout, r'voice_mode\s+false')


if __name__ == '__main__':
    unittest.main()
