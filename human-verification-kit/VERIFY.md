# Detailed Offline Verification Instructions

## 1. Operating Environment
You can run this verification kit on any system with Python 3.8+ and no active internet connection:
- Linux (Ubuntu, Debian, Fedora, Arch, Alpine)
- macOS (Intel and Apple Silicon)
- Windows 10/11 (PowerShell or WSL)

## 2. Air-Gapped Verification Procedure
1. Disconnect network cable or turn off Wi-Fi.
2. In the kit directory, run:
   ```bash
   python3 verify.py
   ```
3. To generate machine-readable JSON output:
   ```bash
   python3 verify.py --json
   ```
4. To enforce strict production pass (will exit code 1 because release is blocked):
   ```bash
   python3 verify.py --strict-production
   ```

## 3. Exit Code Semantics
- `0`: All required verification profile checks passed (evidence is authentic and untampered; gates evaluated fail-closed).
- `1`: A cryptographic check or file digest FAILED.
- `2`: An unsupported fixture class was encountered.
- `3`: Harness error (malformed JSON or corrupted file).
- `4`: Missing dependency (`cryptography` library).

## 4. Tamper Testing (Verify the Verifier)
You can test the verifier's sensitivity:
1. Edit any byte in `certificate.json` or `merkle_fixtures.json`.
2. Run `python3 verify.py`.
3. The verifier will immediately exit with code `1` or `3` and report the exact failure.
