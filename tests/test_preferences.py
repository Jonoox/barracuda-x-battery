"""Exercise the language-select API without communicating with Windows or a headset."""
import ctypes
from contextlib import ExitStack
import os
import runpy
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class FakeDLL:
    def __getattr__(self, attr):
        def fake(*args):
            return 1
        setattr(self, attr, fake)
        return fake


class PreferenceTest(unittest.TestCase):
    def test_language_persists_without_losing_other_preferences(self):
        with tempfile.TemporaryDirectory() as temp, \
                patch.dict(os.environ, {'BARRACUDA_DB': str(Path(temp) / 'history.db')}), \
                patch.object(ctypes, 'WinDLL', lambda *args, **kwargs: FakeDLL(), create=True), \
                patch.dict(sys.modules, {'hid': types.ModuleType('hid'), 'winreg': types.ModuleType('winreg')}), \
                ExitStack() as cleanup:
            app = runpy.run_path(str(ROOT / 'app.pyw'))
            api = app['Api']()
            cleanup.callback(api._history.db.close)
            app['save_prefs'](on_top=True)
            self.assertEqual(api.meta()['language'], 'pl')
            self.assertEqual(dict(api.meta()['eq_presets'])[7], 'Gra')
            self.assertEqual(api.set_language('tr'), 'tr')
            reopened = app['Api']()
            cleanup.callback(reopened._history.db.close)
            self.assertEqual(reopened.meta()['language'], 'tr')
            self.assertEqual(dict(api.meta()['eq_presets'])[7], 'Oyun')
            self.assertEqual(app['load_prefs'](), {'on_top': True, 'language': 'tr'})
            with self.assertRaises(ValueError):
                api.set_language('xx')
            self.assertEqual(app['current_language'](), 'tr')
            api.set_language('en')
            self.assertEqual(dict(api.meta()['eq_presets'])[7], 'Game')


if __name__ == '__main__':
    unittest.main()
