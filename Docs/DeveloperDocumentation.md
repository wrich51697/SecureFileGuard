# SecureFileGuard — Developer notes

The current workflow stages plaintext, streams it to ClamAV, blocks non-clean results, encrypts clean bytes, and writes SQLite records. File uploads use generated temporary paths. Tests isolate network and email integrations. See README for known security and transactional limitations.

## Module responsibilities

| Module | Responsibility |
|---|---|
| `src/file_upload.py` | Extension/size validation and unique plaintext staging paths. |
| `src/malware_scan.py` | Stream staged bytes to loopback ClamAV; distinguish clean, detection, and error. |
| `src/core/processing.py` | Enforce ordering and remove staged plaintext in a `finally` block. |
| `src/encryption.py` | AES-EAX envelope and explicit key configuration. |
| `src/db.py` | Metadata records, encrypted BLOB records, and audit events. |
| `src/gateway/` | Local HTTP upload adapter and optional email demonstration. |
| `src/notification.py` | SMTP helper; not called automatically during upload processing. |

## Result contract

- `success`: an explicit clean scan was followed by encryption and storage.
- `blocked`: the scanner reported a detection; storage was not attempted.
- `error`: validation, configuration, scanner availability, or processing failed.

Callers must not interpret a missing threat string as a successful scan. The frontend displays status and messages as text, never injected HTML.

## Encryption and storage

`ENCRYPTION_KEY` encodes a locally generated 32-byte key as 64 hexadecimal characters. There is no fallback password. The stored BLOB is base64 of `nonce (16 bytes) + EAX authentication tag (16 bytes) + ciphertext`. The key is not stored in either database; its SHA-256 identifier is recorded in metadata.

The passphrase-derivation, key-age, metadata-encryption, and batch-encryption helpers remain academic examples. They do not implement key rotation or enforce a storage-key expiration policy. The active workflow uses the configured raw key. Metadata is plaintext SQLite data. Keep the key backed up separately.

Metadata and encrypted contents use two databases. Their writes are not atomic across database files. Audit failures can also cause an error result after a content write. A transactional redesign, retrieval interface, and migration strategy are future work.

## Verification boundaries

Run `python -m unittest discover -s tests -v`. HTTP and processing tests use mocks for external services, while database and encryption tests exercise local implementations. No test sends real mail or starts/elevates a daemon. Set `RUN_CLAMAV_INTEGRATION=1` deliberately to enable the local connectivity probe; it is not a malware-detection benchmark.

[Current setup, verification, and limitations](../README.md)
