# file_upload.py
# Author: William Richmond
# Date: 2024-11-17
# Class: CYBR-260-45
# Assignment: Final Project
# Description: Handles file upload, validation, and saving with enhanced security features for SecureFileGuard.
# Revised on: 2024-12-08

from pathlib import Path
import tempfile

MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {'.txt', '.pdf', '.docx'}


def validate_filename(name):
    """Reject path components on both Windows and POSIX before any write."""
    if (not name or name in ('.', '..') or len(name) > 255
            or any(character in name for character in '/\\:<>"|?*')
            or any(ord(character) < 32 for character in name)
            or name.endswith((' ', '.'))):
        raise ValueError('Use a plain filename without path components.')
    if Path(name).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise ValueError('Unsupported file type')
    return name


class FileUploader:
    """Stage bounded plaintext for scanning; encryption belongs after the scan."""

    def __init__(self, metadata_manager=None, sandbox_dir='sandbox'):
        self.sandbox_dir = Path(sandbox_dir)

    @staticmethod
    def validate_file_type(file_path):
        return Path(file_path).suffix.lower() in ALLOWED_EXTENSIONS

    @staticmethod
    def validate_file_size(file_path, max_size=MAX_FILE_SIZE):
        return Path(file_path).stat().st_size <= max_size

    def upload_file(self, file_path):
        source = Path(file_path)
        if not source.is_file():
            return {'status': 'error', 'message': 'File not found'}
        if not self.validate_file_type(source):
            return {'status': 'error', 'message': 'Unsupported file type'}
        # Bound the actual read as well as the earlier stat: the file may change.
        with source.open('rb') as file:
            data = file.read(MAX_FILE_SIZE + 1)
        if len(data) > MAX_FILE_SIZE:
            return {'status': 'error', 'message': 'File size exceeds limit'}
        self.sandbox_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=self.sandbox_dir, suffix=source.suffix.lower(), delete=False) as staged:
            try:
                staged.write(data)
            except BaseException:
                staged.close()
                Path(staged.name).unlink(missing_ok=True)
                raise
        return {'status': 'success', 'sandbox_path': staged.name}
