**Atlas edition** — Follow START-HERE.md for launch instructions. The older demo instructions below apply only to QA.

# TalentBridge Secure
Run Docker Desktop. From the extracted folder containing compose.yaml, run docker compose up --build. If 8126 is occupied, use docker compose run --build --rm -p 127.0.0.1:8127:8000 portal and visit http://localhost:8127/portal/ instead. The demo database resets at shutdown. Remove the temporary entry from your authenticator when done.

## Sign-in
Both account types use the existing bcrypt password hashes and JWT sessions. New and reset passwords need at least eight characters, including uppercase, lowercase, a decimal digit and a symbol. Maximum 72 UTF-8 bytes. Existing accounts can still sign in.

## Optional authenticator MFA
On either dashboard select Security. Enter the account password and choose Get setup key. In an authenticator app add a manual time-based entry using the displayed key, six digits and 30-second intervals. Confirm the current code within ten minutes. Save the single-use recovery code somewhere private. All sessions expire on activation. Sign in and enter a fresh authenticator code when asked. If you lose the device, use the recovery code after your password, then pair a new device. This disables the old factor. Password reset alone does not disable MFA. Five attempts are allowed per five-minute window for factor verification or setup. Swagger password login is unavailable for MFA accounts.

## Deployment boundary
Local release only. Do not expose demo mode. New accounts require an emailed code. Live password reset needs SMTP. Use a unique persistent high-entropy JWT_SECRET for each persistent installation. The authenticator encryption key depends on that secret. Changing it without migrating MFA records breaks enrolled logins. Before public launch plan key management and recovery, configure TLS, rate limiting for password attempts, production storage, and review session handling. Do not commit credentials.
