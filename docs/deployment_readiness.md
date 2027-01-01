# Deployment readiness

Local guest image builds from cloud/guest/build.py. The generated API Dockerfile uses a read-only synthetic bundle and writable SQLite state. Vercel builds the Vite UI with npm ci and npm run build. The generated vercel.json proxies /api/v1 to the configured Railway service. Railway health uses /api/v1/readiness. Use one replica and a persistent volume for MULE_DB. Configure MULE_MODE, MULE_SESSION_SECRET, MULE_ALLOWED_ORIGINS, MULE_ALLOWED_HOSTS, MULE_COOKIE_SECURE, MULE_FORCE_HTTPS and MULE_DB. Keep COPILOT_PROVIDER local. Set the signing secret through the host secret store.

Build locally with .venv/Scripts/python cloud/guest/build.py UNIQUE_SUFFIX, then docker build -t muletrace:release .cloud-state/guest-UNIQUE_SUFFIX/api. In its ui directory run npm ci and npm run build. Check readiness and guest workflows before any approved deployment. The package builder protects existing outputs.

Railway free capacity and volume limits require current account verification. A continuously running service can exhaust the allowance. See docs/phase9a_operations.md. Vercel Hobby eligibility depends on personal noncommercial use. Live configuration and billing were not inspected during this audit.

Back up SQLite with cloud/backup_restore.py backup and verify as documented in phase9a_operations.md. Store encrypted copies privately. Stop writes before restoring to an unused filename. Point MULE_DB at the verified file and select the compatible prior image and frontend deployment. Keep the original volume intact. Verify scoped access and readiness before reopening. Rotate secrets after compromise. No deployment was performed.
