#!/usr/bin/env bash
# CAIN-42 public verification surface — offline entrypoint.
# Exit 0 only if every check in this repository passes.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
FULL=0
[ "${1:-}" = "--full" ] && FULL=1

pass=0; fail=0
ok()   { printf '  [PASS] %s\n' "$1"; pass=$((pass+1)); }
bad()  { printf '  [FAIL] %s\n' "$1"; fail=$((fail+1)); }
say()  { printf '\n%s\n' "$1"; }

say "CAIN-42 public verification surface"
printf 'Status: AGI NOT ESTABLISHED | RSI EXPERIMENTAL | LEVEL E NOT ESTABLISHED\n'
printf 'A verifier pass is integrity, not scientific truth.\n'

say "0. Environment"
if command -v python3 >/dev/null 2>&1; then
  ok "python3: $(python3 -V 2>&1)"
else
  bad "python3 not found"; echo "Cannot continue."; exit 1
fi
if python3 -c 'import cryptography' >/dev/null 2>&1; then
  ok "cryptography: $(python3 -c 'import cryptography;print(cryptography.__version__)' 2>/dev/null)"
else
  bad "cryptography not installed (run: python3 -m pip install cryptography)"
fi

say "1. Manifest integrity"
if [ -f MANIFEST.sha256 ]; then
  if sha256sum -c --quiet MANIFEST.sha256 >/dev/null 2>&1; then
    ok "MANIFEST.sha256: all listed files match"
  else
    bad "MANIFEST.sha256 mismatch (run: sha256sum -c MANIFEST.sha256)"
  fi
else
  bad "MANIFEST.sha256 missing"
fi

say "2. Human verification kit (offline)"
if python3 human-verification-kit/verify.py >/tmp/cain_kit.out 2>&1; then
  ok "human-verification-kit: cryptographic checks passed"
else
  bad "human-verification-kit failed (see /tmp/cain_kit.out)"
  tail -5 /tmp/cain_kit.out | sed 's/^/         /'
fi

say "3. Public verifier vs sample evidence bundle"
if python3 verifiers/public-verifier/verify_cain42.py fixtures/sample-evidence-bundle >/tmp/cain_pub.out 2>&1; then
  ok "public verifier: sample bundle VERIFIED"
else
  bad "public verifier failed on sample bundle"
  tail -5 /tmp/cain_pub.out | sed 's/^/         /'
fi

say "4. Clean-room verifier syntax (19 verifiers)"
compiled=0; cfail=0
while IFS= read -r f; do
  if python3 -m py_compile "$f" >/dev/null 2>&1; then compiled=$((compiled+1)); else cfail=$((cfail+1)); echo "         bad: $f"; fi
done < <(find verifiers/clean-room -name '*.py' -type f | sort)
if [ "$cfail" -eq 0 ]; then ok "$compiled verifier source files compile"; else bad "$cfail verifier source files failed to compile"; fi

say "5. Auditor evidence verifier"
if python3 auditor-kit/cain_evidence_verify.py merkle-demo >/tmp/cain_aud.out 2>&1; then
  if grep -q '"inclusion_verified": true' /tmp/cain_aud.out; then
    ok "auditor verifier: merkle-demo inclusion verified"
  else
    bad "auditor verifier ran but inclusion did not verify"
  fi
else
  bad "auditor verifier failed (see /tmp/cain_aud.out)"
fi

if [ "$FULL" -eq 1 ]; then
  say "6. Independent review package (full re-analysis + tamper suite)"
  if [ -x independent-review/setup.sh ] || [ -f independent-review/setup.sh ]; then
    if ( cd independent-review && bash ./setup.sh ) >/tmp/cain_full.out 2>&1; then
      ok "independent-review: setup.sh completed"
      grep -E 'KSR-83|KSR-92|re-analysis|tamper|calibration' /tmp/cain_full.out | tail -8 | sed 's/^/         /'
    else
      bad "independent-review setup.sh failed (see /tmp/cain_full.out)"
      tail -8 /tmp/cain_full.out | sed 's/^/         /'
    fi
  else
    bad "independent-review/setup.sh missing"
  fi
fi

say "Summary"
printf '  checks passed: %d\n  checks failed: %d\n' "$pass" "$fail"
if [ "$fail" -eq 0 ]; then
  printf '\nRESULT: PASS — record integrity verified. Integrity is not truth.\n'
  exit 0
else
  printf '\nRESULT: FAIL — see failures above.\n'
  exit 1
fi
