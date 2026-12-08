import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from altior.key_store import get_existing_key, load_or_create_key, SERVICE_NAME


class FakeKeyring:
    def __init__(self): self.values = {}
    def get_password(self, service, account): return self.values.get((service, account))
    def set_password(self, service, account, value): self.values[(service, account)] = value


class DocumentKeyStoreTests(unittest.TestCase):
    def setUp(self): self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name); self.key_path = self.root / '.altior-document.key'
    def tearDown(self): self.tmp.cleanup()

    def test_os_keyring_is_preferred_and_no_local_key_file_is_created(self):
        fake = FakeKeyring()
        with patch('altior.key_store._keyring_module', return_value=fake):
            key, backend = load_or_create_key(self.root, self.key_path, encrypted_files_exist=False)
            restored, restored_backend = get_existing_key(self.root, self.key_path)
        self.assertEqual(backend, 'os-keyring')
        self.assertEqual(restored_backend, 'os-keyring')
        self.assertEqual(key, restored)
        self.assertFalse(self.key_path.exists())

    def test_local_key_migrates_to_os_keyring_after_confirmed_write(self):
        self.key_path.write_bytes(b'K' * 32)
        fake = FakeKeyring()
        with patch('altior.key_store._keyring_module', return_value=fake):
            key, backend = load_or_create_key(self.root, self.key_path, encrypted_files_exist=True)
        self.assertEqual(key, b'K' * 32)
        self.assertEqual(backend, 'os-keyring')
        self.assertFalse(self.key_path.exists())

    def test_production_mode_fails_closed_without_os_keyring(self):
        with patch('altior.key_store._keyring_module', return_value=None), patch.dict(os.environ, {'ALTIOR_REQUIRE_OS_KEYRING': '1'}):
            with self.assertRaisesRegex(RuntimeError, 'Se exige el almacén seguro'):
                load_or_create_key(self.root, self.key_path, encrypted_files_exist=False)
        self.assertFalse(self.key_path.exists())

    def test_missing_key_does_not_regenerate_for_existing_encrypted_documents(self):
        with patch('altior.key_store._keyring_module', return_value=None):
            with self.assertRaisesRegex(RuntimeError, 'Falta la clave local'):
                load_or_create_key(self.root, self.key_path, encrypted_files_exist=True)
        self.assertFalse(self.key_path.exists())

if __name__ == '__main__': unittest.main()
