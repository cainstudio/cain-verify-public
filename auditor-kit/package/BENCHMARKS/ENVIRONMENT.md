# Benchmark environment specification

- **Supported:** any OS with CPython 3.9 or newer. The isolation and cold options need Linux (`unshare` from util-linux, and `posix_fadvise`).
- **Preparation (outside the timed window):** download the ZIP, verify its hash, authenticate the anchor, obtain the verifier. Nothing is installed: the verifier uses only the standard library.
- **Timed window:** one fresh `python3 -I` process per run. Its time includes interpreter start-up.
- **Network:** with `--isolate-network`, each run executes in a new network namespace. Isolation is proven by a failed outbound connection, and that proof is recorded in the output.
- **Cache:** the default is warm. With `--cold`, the ZIP and the verifier are evicted from the page cache before each run. A fully cold system cache needs root (`echo 3 > /proc/sys/vm/drop_caches`) and is not done by this harness.
- **Acceptance:** at least 30 runs; every run must produce the expected verdict with valid output in 42 s or less. Failed and slow runs are never excluded.
