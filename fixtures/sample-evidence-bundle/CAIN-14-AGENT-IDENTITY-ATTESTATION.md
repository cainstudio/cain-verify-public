# CAIN 14.0: AGENT IDENTITY & RUNTIME ATTESTATION
## Cryptographic Model Fingerprints, Execution Sandboxes & Privilege Escalation Defenses

### 1. Agent Identity Primitive

An agent identity in CAIN 14.0 is not an arbitrary string or API key. It is a signed, composite identity bound to:
1. **Model Checkpoint Digest:** SHA-256 hash of model weights, alignment manifests, and parameter quantization.
2. **Execution Environment Attestation:** Process PID, container cgroup, network namespace isolation, and active eBPF sensors.
3. **Declared Role & Skill Manifest:** Cryptographically signed capabilities and authorized resource scopes.
4. **Ephemeral Ed25519 Public Key:** Short-lived keys rotated every session.

### 2. Model & Skill Substitution Defense

If an attacker modifies a model checkpoint or swaps an agent skill during execution:
- The `AgentIdentityAttestationFabric14` detects the hash mismatch.
- Runtime attestation verification fails immediately.
- CAIN issues an autonomous containment quarantine receipt and terminates execution.
