# SecureFileGuard

**Academic security prototype — not production-ready.** Created by William Richmond for CYBR-260-45, Security Scripting with Python (November–December 2024).

The code explores file validation, local ClamAV scanning, AES-EAX encryption, SQLite metadata/storage, and a FastAPI upload interface. Current portfolio maintenance corrects unsafe workflow ordering and adds offline regression tests. It does not certify the application as secure.

## Implemented workflow

1. Require an explicitly configured encryption key.
2. Validate an allowed extension (`.txt`, `.pdf`, `.docx`) and a 10 MiB file limit.
3. Stage plaintext under a generated filename.
4. Stream plaintext to a local ClamAV daemon. **Only an explicit clean result allows storage.** Errors, unexpected results, and detections stop the workflow.
5. Encrypt the clean content with AES-EAX and store the encrypted bytes in SQLite.
6. Remove the staged plaintext after processing.

The original README advertised VirusTotal, network monitoring, and machine-learning detection. Those capabilities are **not implemented** in the current application. Email is an optional, explicitly enabled demo endpoint; uploads do not automatically send email or retain detected files in quarantine.

## Setup

Use Python 3.10 or newer and a virtual environment:

```sh
git clone https://github.com/wrich51697/SecureFileGuard.git
cd SecureFileGuard
python -m venv .venv
```

Activate with `.venv\Scripts\activate` on Windows or `source .venv/bin/activate` on macOS/Linux, then:

```sh
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

The default tests use synthetic data, temporary files, mocked scanning, and mocked SMTP. They require no API key, mail account, elevated privileges, or ClamAV daemon. The live daemon probe is skipped unless `RUN_CLAMAV_INTEGRATION=1` is set deliberately. No tests establish real-world malware detection performance.

## Local demonstration

Copy `.env.example` to `.env`. Generate a key locally:

```sh
python -c "import secrets; print(secrets.token_hex(32))"
```

Place that value in `ENCRYPTION_KEY` (64 hexadecimal characters). Keep the key private and backed up: losing or replacing it prevents decrypting previously stored content. Existing files from the old passphrase workflow are not migrated by this maintenance update. Use a separate test directory/database when evaluating it.

Install and configure ClamAV separately with current signatures and a daemon restricted to `127.0.0.1:3310`. The application does not start ClamAV or elevate privileges. Once it is available:

```sh
python main.py
```

For the browser demonstration, use two terminals from the repository root:

```sh
python -m uvicorn src.gateway.app:app --host 127.0.0.1 --port 8000
python -m http.server 8080 --bind 127.0.0.1 --directory frontend
```

Open `http://127.0.0.1:8080`. The upload route is `POST /api/upload/upload`. Selecting a file does not upload it until the upload button is used; dropping a file uploads immediately.

## Limits and remaining work

- Local demo only: no authentication, authorization, rate limiting, or hardened ingress controls. CORS is not an authentication boundary. Do not expose the service publicly.
- File extensions are checked; content types are not deeply validated. Request parsing may spool data before the endpoint's 10 MiB check.
- File metadata and encrypted contents use separate databases without a shared transaction; a partial database failure can leave an orphaned record. A retrieval UI and key rotation/migration are not implemented.
- Plaintext temporary-file deletion is ordinary deletion, not secure erasure. Memory and crash recovery have not been hardened.
- A clean antivirus response is not proof a document is safe. Actual ClamAV, SMTP delivery, and interactive browser behavior need separate integration checks.

See [developer notes](Docs/DeveloperDocumentation.md) and [installation notes](Docs/InstallationGuide.md).

William Richmond — [portfolio](https://www.wbr.it.com/). MIT license; see LICENSE. The original coursework credited Volodymyr Krushynskyi for suggesting VirusTotal integration; that integration remains unimplemented.
