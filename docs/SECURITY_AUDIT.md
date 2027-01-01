# Security audit

The browser receives a secure HTTP-only guest cookie and CSRF token. Mutations require origin and CSRF checks. Guest identities are generated server-side. State queries scope access to the current actor. Reset revokes the session and removes its state. Expiry is enforced by the server and guest cleanup. Guest administration is denied.

Local security checks cover expiry, reset, quotas, request size and restricted routes. Browser guest.spec.ts exercises two independent contexts, cross-guest export and mutation denial. Keep signing secrets in the host secret store. Restrict CORS to the exact frontend origin and trust proxy headers only behind a controlled proxy. The single instance uses in-process rate limits. Replicas require shared limits and coordinated storage. Keep the database and backups private. Rotate secrets and revoke sessions after exposure. Copilot stays local unless explicitly authorized. No penetration test or live environment audit was performed.
