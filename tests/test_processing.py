# Author: William Richmond
# Description: Regression checks for scan-before-encrypt and fail-closed storage.
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from src.core.processing import process_file
from src.encryption import decrypt_file, load_storage_key


class ProcessingTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / 'source.txt'
        self.source.write_bytes(b'original plaintext')
        self.stage = self.root / 'stage.txt'
        self.stage.write_bytes(self.source.read_bytes())
        self.metadata = Mock()
        self.storage = Mock()
        self.env = patch.dict(os.environ, {'ENCRYPTION_KEY': '11' * 32})
        self.env.start()
        self.addCleanup(self.env.stop)

    def process(self, scan):
        with patch('src.core.processing.FileUploader') as upload, patch('src.core.processing.MalwareScanner') as scanner:
            upload.return_value.upload_file.return_value = {'status': 'success', 'sandbox_path': str(self.stage)}
            scanner.return_value.scan_file.side_effect = scan
            return process_file(self.metadata, self.storage, self.source)

    def test_scan_sees_plaintext_and_storage_can_decrypt(self):
        def scan(path):
            self.assertEqual(Path(path).read_bytes(), b'original plaintext')
            self.storage.store_secure_file.assert_not_called()
            return {'status': 'clean', 'threat': None}
        result = self.process(scan)
        self.assertEqual(result['status'], 'success')
        ciphertext = self.storage.store_secure_file.call_args.args[0]
        self.assertEqual(decrypt_file(ciphertext, load_storage_key()), b'original plaintext')
        self.assertFalse(self.stage.exists())

    def test_non_clean_results_never_store(self):
        for status in ('error', 'suspicious', 'unknown'):
            with self.subTest(status=status):
                self.stage.write_bytes(b'original plaintext')
                result = self.process(lambda path: {'status': status, 'threat': 'test'})
                self.assertNotEqual(result['status'], 'success')
                self.storage.store_secure_file.assert_not_called()
                self.metadata.store_metadata.assert_not_called()
                self.assertFalse(self.stage.exists())

    def test_scanner_exception_cleans_plaintext(self):
        def scan(path):
            raise OSError('daemon failure')
        self.assertEqual(self.process(scan)['status'], 'error')
        self.assertFalse(self.stage.exists())

    def test_missing_key_fails_before_staging(self):
        with patch.dict(os.environ, {'ENCRYPTION_KEY': ''}), patch('src.core.processing.FileUploader') as uploader:
            self.assertEqual(process_file(self.metadata, self.storage, self.source)['status'], 'error')
            uploader.assert_not_called()

    def test_invalid_keys_are_rejected(self):
        for value in ('', 'password', 'z' * 64, ' ' * 64):
            with patch.dict(os.environ, {'ENCRYPTION_KEY': value}), self.assertRaises(ValueError):
                load_storage_key()
