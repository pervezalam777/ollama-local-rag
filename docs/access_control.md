# Access Control & Security

## Authentication
All dashboard access requires multi-factor authentication (MFA). We support TOTP authenticator apps and hardware security keys (WebAuthn). SMS-based MFA is not recommended and will be removed in a future release.

## Role-Based Access Control
Roles follow least privilege: Viewer (read-only), Developer (deploy and rollback), and Admin (billing, member management, API key rotation). API keys are scoped per role and can be rotated without downtime; rotated keys keep working for a 24-hour grace period.

## Audit Logging
Every privileged action writes an immutable audit log entry: who, what, when, and from which IP. Audit logs are retained for one year and can be streamed to a SIEM via the enterprise audit webhook. Failed login attempts lock an account for 15 minutes after five consecutive failures.