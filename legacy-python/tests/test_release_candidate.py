from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ReleaseCandidateConsistencyTests(unittest.TestCase):
    def test_app_has_single_release_candidate_version(self):
        app = (ROOT / 'app.py').read_text(encoding='utf-8')
        self.assertIn("APP_VERSION = '0.68.0-rc14'", app)
        self.assertIn("APP_VERSION_LABEL = 'RC integrada 0.68.0-rc14'", app)
        self.assertNotRegex(app, r'Gestión Jurídica · v(?:5[6-9]|6[0-4])')
        self.assertNotIn('ALTIOR v57', app)

    def test_installers_are_labelled_as_nonproduction_candidate(self):
        mac = (ROOT / 'INSTALAR_MAC.command').read_text(encoding='utf-8')
        win = (ROOT / 'INSTALAR_WINDOWS.bat').read_text(encoding='utf-8')
        self.assertIn('ALTIOR-RC-integrada', mac)
        self.assertIn('RC integrada 0.68.0-rc14', win)
        self.assertIn('no es una app firmada/notarizada', mac)
        self.assertIn('No usar todavia con datos juridicos sensibles', win)

    def test_all_declared_modules_have_dispatch_routes(self):
        app = (ROOT / 'app.py').read_text(encoding='utf-8')
        match = re.search(r'MODULES=\[(.*?)\]\n', app, re.S)
        self.assertIsNotNone(match)
        names = re.findall(r"\('([^']+)'\s*,", match.group(1))
        self.assertGreaterEqual(len(names), 25)
        dispatch = app[app.index('    def show_module(self,name):'):app.index('    def dashboard(self):')]
        # A route may be an explicit condition or the final explicit placeholder branch.
        missing = [name for name in names if name not in dispatch]
        self.assertEqual(missing, [], f'Módulos sin referencia en show_module: {missing}')

if __name__ == '__main__':
    unittest.main()
