# CAIN 14.0: GOVERNED MEMORY SOVEREIGNTY
## Write/Read Path Provenance, Vector Poisoning Defenses & Cross-Tenant Isolation

### 1. Memory Governance Subsystem

Agent memory represents a critical attack surface for backdoor injection and oracle poisoning.
CAIN 14.0 places all semantic, episodic, and procedural memory behind the `MemorySovereigntyEngine14`:
- **Write Path:** Requires cryptographic author ID, source provenance, evidence tier, and sanitization pass.
- **Read Path:** Strictly scoped by tenant tag. Cross-tenant memory access is physically blocked.
- **TTL Expiration:** Stale memories automatically lose execution authority upon TTL expiration.
