# src/core/processing.py
# Author: William Richmond
# Date: 2024-12-08
# Class: CYBR-260-45
# Assignment: Final Project
# Description: Centralized processing logic for SecureFileGuard workflows.
# Revised on: 2024-12-08

from datetime import datetime, timezone
import hashlib
from pathlib import Path
from dotenv import load_dotenv
from src.file_upload import FileUploader
from src.malware_scan import MalwareScanner
from src.encryption import encrypt_file, load_storage_key
from src.logger_config import LoggerConfig

logger = LoggerConfig('processing', 'processing.log').get_logger()

# Load only the project's explicit configuration file; existing environment wins.
load_dotenv(Path(__file__).resolve().parents[2] / '.env', override=False)


def print_colored(message, level='info'):
    print(message)


def process_file(metadata_manager, secure_storage_manager, file_path, original_filename=None):
    """Validate -> stage plaintext -> scan -> encrypt -> store. Every non-clean result stops storage."""
    staged_path = None
    try:
        # Missing configuration must stop the workflow before copying user data.
        encryption_key = load_storage_key()
        upload = FileUploader(metadata_manager).upload_file(file_path)
        if upload['status'] != 'success':
            return {'status': 'error', 'message': upload['message']}
        staged_path = Path(upload['sandbox_path'])
        scan = MalwareScanner().scan_file(staged_path)
        if scan.get('status') != 'clean':
            metadata_manager.log_audit_event('Malware Scan', 'Storage blocked by scan result.', 'failure')
            return {'status': 'blocked' if scan.get('status') == 'suspicious' else 'error',
                    'message': 'File was not stored.', 'threat': scan.get('threat')}

        data = staged_path.read_bytes()
        encrypted = encrypt_file(data, encryption_key)
        metadata = {
            'original_filename': original_filename or Path(file_path).name,
            'file_size': len(data),
            'upload_time': datetime.now(timezone.utc).isoformat(),
            'encryption_key_hash': hashlib.sha256(encryption_key).hexdigest(),
            # Contents live in SQLite, not at a fictitious filesystem path.
            'encrypted_file_path': None,
        }
        secure_storage_manager.store_secure_file(encrypted, metadata)
        metadata_manager.store_metadata(metadata)
        metadata_manager.log_audit_event('File Processing', 'Clean scan followed by encrypted storage.')
        return {'status': 'success', 'message': 'Scan completed; encrypted file stored.', 'threat': None}
    except Exception:
        logger.exception('File processing failed.')
        return {'status': 'error', 'message': 'Processing failed; check local configuration and logs.'}
    finally:
        if staged_path is not None:
            staged_path.unlink(missing_ok=True)
