# Security policy

## Supported versions
Only the latest release (0.2.x) receives security fixes.

## Reporting a vulnerability
Use GitHub private vulnerability reporting: open the repository's **Security** tab, then **Report a vulnerability**
(https://github.com/kumarc101203/Digital-Evidence-Integrity-and-Tamper-Detection-System/security/advisories/new).
Do not open a public issue. Expect an acknowledgement within 7 days; this is a student project maintained on a best-effort basis.

## Scope
In scope: signature or hash-chain bypass, ledger tampering that verification misses, path traversal, API authentication bypass, key leakage.
Out of scope: attacks that need write access to the signing private key, a compromised host OS, and the documented limits in `docs/limitations.md` and `docs/threat-model.md`.