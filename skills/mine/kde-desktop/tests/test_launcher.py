"""Test caller identity, output selection and launch matching."""

import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

SCRIPT = Path(__file__).parents[1] / "scripts" / "launch-on-other-screen.py"
SPEC = importlib.util.spec_from_file_location("launcher", SCRIPT)
launcher = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(launcher)


# Build minimal window metadata for placement tests.
def window(pid, output="DP-1", identity="caller", app="terminal"):
    return {"id": identity, "pid": pid, "output": output, "appId": app}


# Cover placement and caller-selection edge cases.
class LauncherTests(unittest.TestCase):
    # Ignore focus and select the nearest ancestor, even with other instances alive.
    def test_invoking_instance_not_other_terminal(self):
        snapshot = {"outputs": ["DP-1", "eDP-1"],
                    "windows": [window(90, "eDP-1", "other"), window(40)]}
        self.assertEqual(launcher.placement(snapshot, [60, 50, 40, 1]),
                         {"source": window(40), "target": "eDP-1"})

    # An ambiguous shared terminal process must not silently select one window.
    def test_multiple_windows_same_pid_fail_closed(self):
        snapshot = {"outputs": ["DP-1", "eDP-1"],
                    "windows": [window(40), window(40, "eDP-1", "second")]}
        with self.assertRaisesRegex(RuntimeError, "multiple windows"):
            launcher.placement(snapshot, [60, 40])
        self.assertEqual(launcher.placement(snapshot, [], "second")["target"], "DP-1")

    # Refuse to use a missing source rather than falling back to active focus.
    def test_unknown_source_fails(self):
        with self.assertRaisesRegex(RuntimeError, "No unique"):
            launcher.placement({"outputs": ["A", "B"], "windows": []}, [9])

    # A single monitor needs neither movement nor a guessed source window.
    def test_single_output_launches_normally(self):
        self.assertEqual(launcher.placement({"outputs": ["A"], "windows": []}, []),
                         {"target": None, "source": None})
        with self.assertRaisesRegex(RuntimeError, "no available outputs"):
            launcher.placement({"outputs": [], "windows": []}, [])

    # Make multi-output selection deterministic and disallow the caller's output.
    def test_multiple_outputs_and_explicit_target(self):
        snapshot = {"outputs": ["DP-3", "eDP-1", "DP-1"], "windows": [window(40)]}
        self.assertEqual(launcher.placement(snapshot, [40])["target"], "DP-3")
        self.assertEqual(launcher.placement(snapshot, [40], output="eDP-1")["target"], "eDP-1")
        with self.assertRaisesRegex(RuntimeError, "Requested output"):
            launcher.placement(snapshot, [40], output="DP-1")

    # A reused app process is accepted only with an explicit exact app-ID match.
    def test_descendant_matching_and_opt_in_reuse(self):
        with patch.object(launcher, "ancestors", return_value=[80, 70, 1]):
            self.assertTrue(launcher.matches_launch(window(80), 70))
            self.assertFalse(launcher.matches_launch(window(80), 90))
            self.assertFalse(launcher.matches_launch(window(80), 90, "term"))
            self.assertTrue(launcher.matches_launch(window(80), 90, "terminal"))
            self.assertFalse(launcher.matches_launch(window(80), None, "terminal"))

    # Verify the live Linux parser includes the actual caller and its parent.
    def test_real_process_ancestry(self):
        self.assertEqual(launcher.ancestors(os.getpid())[:2], [os.getpid(), os.getppid()])

    # A shared service must resolve the forwarded Konsole session, not its own parent.
    def test_shared_server_uses_invoking_session(self):
        bus = MagicMock()
        bus.get_object.return_value.foregroundProcessId.return_value = 60
        bus.get_object.return_value.GetConnectionUnixProcessID.return_value = 40
        env = {"KONSOLE_DBUS_SERVICE": ":1.42", "KONSOLE_DBUS_SESSION": "/Sessions/3"}
        with patch.object(launcher, "ancestors", side_effect=[[100, 20, 1], [60, 50, 40]]), \
             patch.object(launcher.Path, "read_bytes", return_value=b"opencode\0serve\0--service\0"), \
             patch.dict(os.environ, env, clear=True):
            self.assertEqual(launcher.caller_ancestors(bus), [60, 50, 40])
        bus.get_object.assert_any_call(":1.42", "/Sessions/3")

    # A mismatched forwarded terminal identity cannot redirect unrelated windows.
    def test_shared_server_rejects_unverified_terminal(self):
        bus = MagicMock()
        bus.get_object.return_value.foregroundProcessId.return_value = 60
        bus.get_object.return_value.GetConnectionUnixProcessID.return_value = 99
        env = {"KONSOLE_DBUS_SERVICE": ":1.42", "KONSOLE_DBUS_SESSION": "/Sessions/3"}
        with patch.object(launcher, "ancestors", side_effect=[[100, 20], [60, 40]]), \
             patch.object(launcher.Path, "read_bytes", return_value=b"opencode\0serve\0--service\0"), \
             patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(RuntimeError, "could not be verified"):
                launcher.caller_ancestors(bus)

    # Missing per-request identity must not fall back to the shared server's terminal.
    def test_shared_server_missing_identity_fails(self):
        with patch.object(launcher, "ancestors", return_value=[100, 20]), \
             patch.object(launcher.Path, "read_bytes", return_value=b"opencode\0serve\0--service\0"), \
             patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "no caller ancestry"):
                launcher.caller_ancestors(MagicMock())


if __name__ == "__main__":
    unittest.main()
