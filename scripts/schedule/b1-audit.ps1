# Daily B1 audit: verifies every signed case and writes <root>\reports\audit_<utc>.json.
# Exit code 1 means at least one case failed; wire that to your alerting (mail, ticket, monitoring).
# Edit the three settings below. No secrets belong in this file: if the signing key is passphrase
# protected, the audit does not need it (verification uses public keys only).
param(
    [string]$Root  = "C:\B1\workspace",     # workspace root created by `b1 init`
    [string]$Actor = "scheduled-audit",     # name recorded in the custody ledger (must be a listed user when RBAC is on)
    [string]$B1    = "C:\B1\.venv\Scripts\b1.exe"
)
$ErrorActionPreference = "Stop"
& $B1 --root $Root audit --all --actor $Actor
exit $LASTEXITCODE
