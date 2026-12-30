"""Tray/window regressions, without a Windows desktop or a headset."""
import ctypes
import runpy
import subprocess
import sys
import threading
import types
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]


class FakeDLL:
    def __getattr__(self, attr):
        def fake(*args):
            return 1
        setattr(self, attr, fake)
        return fake


class FakeKernel(FakeDLL):
    """Minimal named event registry: an event disappears when its last handle closes."""
    def __init__(self):
        self.handles = {}
        self.counter = 0

        def create_event(_, manual, initial, name):
            ctypes.set_last_error(183 if name in self.handles.values() else 0)
            return self.new_handle(name)

        def open_event(access, inherit, name):
            return self.new_handle(name) if name in self.handles.values() else None

        def set_event(handle):
            return handle in self.handles

        def close_handle(handle):
            del self.handles[handle]
            return True

        self.CreateEventW = create_event
        self.OpenEventW = open_event
        self.SetEvent = set_event
        self.CloseHandle = close_handle
        self.WaitForSingleObject = lambda handle, timeout: 258

    def new_handle(self, name):
        self.counter += 1
        self.handles[self.counter] = name
        return self.counter


class FakeEvent:
    def __iadd__(self, handler):
        return self


class TrayLifecycleTest(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.kernel = FakeKernel()
        error = threading.local()
        stack.enter_context(patch.object(ctypes, 'set_last_error', lambda value: setattr(error, 'value', value), create=True))
        stack.enter_context(patch.object(ctypes, 'get_last_error', lambda: getattr(error, 'value', 0), create=True))
        stack.enter_context(patch.object(ctypes, 'WinDLL',
                          lambda name, *args, **kwargs: self.kernel if name == 'kernel32' else FakeDLL(),
                          create=True))
        stack.enter_context(patch.dict(sys.modules, {'hid': types.ModuleType('hid'), 'winreg': types.ModuleType('winreg')}))
        app = runpy.run_path(str(ROOT / 'app.pyw'))
        self.app = app['signal'].__globals__
        self.event_name = self.app['WINDOW_EVENT']

    def new_tray(self):
        tray = self.app['Tray'].__new__(self.app['Tray'])
        tray.window = None
        tray.window_lock = threading.Lock()
        tray.stop = threading.Event()
        tray.icon = Mock()
        tray.language = 'pl'
        tray.warned = False
        return tray

    def test_signaling_does_not_create_or_leak_event(self):
        signal, named_event = self.app['signal'], self.app['named_event']
        self.assertFalse(signal(self.event_name))
        self.assertEqual(self.kernel.handles, {})
        owner, existed = named_event(self.event_name)
        self.assertFalse(existed)
        for _ in range(10):
            self.assertTrue(signal(self.event_name))
            self.assertEqual(self.kernel.handles, {owner: self.event_name})
        self.kernel.CloseHandle(owner)
        self.assertFalse(signal(self.event_name))
        new_owner, existed = named_event(self.event_name)
        self.assertFalse(existed, 'previous window event must not survive the closed window')
        self.kernel.CloseHandle(new_owner)

    def test_failed_signal_also_releases_handle(self):
        owner, _ = self.app['named_event'](self.event_name)
        with patch.object(self.kernel, 'SetEvent', return_value=0):
            self.assertFalse(self.app['signal'](self.event_name))
        self.assertEqual(self.kernel.handles, {owner: self.event_name})
        self.kernel.CloseHandle(owner)

    def test_second_ui_instance_closes_temporary_handle(self):
        owner, _ = self.app['named_event'](self.event_name)
        with patch.dict(sys.modules, {'webview': types.ModuleType('webview')}):
            self.app['run_window']()
        self.assertEqual(self.kernel.handles, {owner: self.event_name})
        self.kernel.CloseHandle(owner)

    def test_closing_ui_releases_owner_handle_and_allows_restart(self):
        # The fake GUI exits directly; the real watch-focus thread must stop before close.
        window = types.SimpleNamespace(events=types.SimpleNamespace(shown=FakeEvent(), closed=FakeEvent()))
        fake_webview = types.ModuleType('webview')
        fake_webview.create_window = Mock(return_value=window)
        fake_webview.start = Mock()
        with patch.dict(sys.modules, {'webview': fake_webview}), patch.dict(self.app, {'Api': Mock()}):
            self.app['run_window']()
            self.assertEqual(self.kernel.handles, {})
            self.app['run_window']()
            self.assertEqual(self.kernel.handles, {})
        self.assertEqual(fake_webview.create_window.call_count, 2)

    def test_tray_reopens_after_window_exit(self):
        tray = self.new_tray()
        first = Mock(pid=100)
        second = Mock(pid=101)
        with patch.object(subprocess, 'Popen', side_effect=[first, second]) as popen:
            tray.open_window()
            first.poll.return_value = 0  # user closed the window
            tray.open_window()
        self.assertEqual(popen.call_count, 2)
        self.assertIs(tray.window, second)

    def test_tray_focuses_running_window_without_duplicate(self):
        tray = self.new_tray()
        tray.window = Mock(pid=100)
        tray.window.poll.return_value = None
        owner, _ = self.app['named_event'](self.event_name)
        with patch.object(subprocess, 'Popen') as popen:
            tray.open_window()
        popen.assert_not_called()
        self.assertEqual(self.kernel.handles, {owner: self.event_name})
        self.kernel.CloseHandle(owner)

    def test_tray_handles_click_during_process_exit(self):
        tray = self.new_tray()
        finished = tray.window = Mock(pid=100)
        finished.poll.return_value = None  # child is still shutting down
        finished.wait.return_value = 0
        with patch.object(subprocess, 'Popen') as popen:
            tray.open_window()
        finished.wait.assert_called_once_with(timeout=0.5)
        popen.assert_called_once()

    def test_tray_does_not_duplicate_a_starting_process(self):
        tray = self.new_tray()
        pending = tray.window = Mock(pid=100)
        pending.poll.return_value = None
        pending.wait.side_effect = subprocess.TimeoutExpired('BarracudaBattery', 0.5)
        with patch.object(subprocess, 'Popen') as popen:
            tray.open_window()
        popen.assert_not_called()

    def test_native_activation_restores_minimized_window(self):
        native = Mock()
        native.IsWindow.return_value = True
        native.IsIconic.return_value = True
        native.SetForegroundWindow.return_value = True
        with patch.dict(self.app, {'_u32': native}):
            self.app['activate_window'](123)
        native.ShowWindowAsync.assert_called_once_with(123, 9)
        native.SetForegroundWindow.assert_called_once_with(123)
        native.FlashWindow.assert_not_called()

    def test_manual_read_shows_polish_notification(self):
        tray = self.new_tray()
        with patch.dict(self.app, {'tray_image': Mock()}):
            tray.show((56, False), '', show_notification=True)
            tray.icon.notify.assert_called_once_with('Poziom baterii: 56%', 'Barracuda X')
            tray.icon.notify.reset_mock()
            tray.show((56, False), '')  # automatic readings should stay quiet
            tray.icon.notify.assert_not_called()
            tray.show(None, 'Brak połączenia', show_notification=True)
            tray.icon.notify.assert_called_once_with('Brak połączenia', 'Barracuda X')

    def test_low_battery_warns_once_until_charged(self):
        tray = self.new_tray()
        with patch.dict(self.app, {'tray_image': Mock()}):
            tray.show((19, False), '')
            tray.show((18, False), '')
            self.assertEqual(tray.icon.notify.call_count, 1)
            tray.show((18, True), '')
            tray.show((18, False), '')
            self.assertEqual(tray.icon.notify.call_count, 2)


if __name__ == '__main__':
    unittest.main()
