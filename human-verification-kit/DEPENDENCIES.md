# CAIN-42 Offline Verification Kit Dependencies

This kit is designed for maximum portability and air-gapped clean-room reproducibility.

## Runtime Requirements
- Python 3.8+ (tested on Python 3.10, 3.11, 3.12, 3.14 on Linux, macOS, and Windows)
- Standard Library Modules: `json`, `hashlib`, `base64`, `sys`, `time`, `pathlib`, `argparse`

## Cryptographic Dependency
- `cryptography` (version 41.0.0+; recommended `cryptography==46.0.3` or newer)
  - Used strictly for PureEd25519 signature verification (`cryptography.hazmat.primitives.asymmetric.ed25519`).
  - Contains zero telemetry, zero analytics, zero external network calls.

Install via pip:
```bash
pip install -r requirements.txt
```
