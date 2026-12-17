# Author: William Richmond
# Description: Temporary staging and cross-platform filename regression tests.
from pathlib import Path
import tempfile
import unittest
from src.file_upload import FileUploader, validate_filename, MAX_FILE_SIZE


class UploadTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / 'example.txt'
        self.source.write_bytes(b'plaintext for scanning')
        self.uploader = FileUploader(sandbox_dir=self.root / 'stage')

    def test_stages_plaintext_with_unique_names(self):
        a = self.uploader.upload_file(self.source)
        b = self.uploader.upload_file(self.source)
        self.assertNotEqual(a['sandbox_path'], b['sandbox_path'])
        self.assertEqual(Path(a['sandbox_path']).read_bytes(), self.source.read_bytes())

    def test_missing_or_unsupported_file(self):
        self.assertEqual(self.uploader.upload_file(self.root / 'missing.txt')['status'], 'error')
        invalid = self.root / 'example.exe'
        invalid.write_bytes(b'x')
        self.assertEqual(self.uploader.upload_file(invalid)['status'], 'error')

    def test_rejects_oversize(self):
        self.source.write_bytes(b'x' * (MAX_FILE_SIZE + 1))
        self.assertEqual(self.uploader.upload_file(self.source)['status'], 'error')

    def test_rejects_paths_on_both_platforms(self):
        for name in ('../x.txt', '..\\x.txt', '/tmp/x.txt', 'C:\\x.txt', '', 'x.exe', 'x.txt\x00'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate_filename(name)

    def test_accepts_plain_supported_name(self):
        self.assertEqual(validate_filename('My report.PDF'), 'My report.PDF')
