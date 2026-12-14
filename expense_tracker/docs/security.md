# Security

| Concern | Measure |
|---|---|
| Passwords | Argon2id hashes (`argon2-cffi`); never stored or logged in plain text; strength rule (8+ chars, letter + digit) |
| Sessions | Signed JWT (HS256) with `exp`; `sub`, `exp` required; short default lifetime (60 min) |
| Authentication errors | Same response for unknown user and wrong password; a dummy hash is verified for unknown users to even out timing |
| Authorization | Every repository query filters by the authenticated user's id; other users' records return `404` |
| Input validation | Pydantic on every request: amount > 0 with 2 decimals, date range, enum values, length limits |
| SQL injection | SQLAlchemy ORM with bound parameters; LIKE wildcards in search are escaped |
| Spreadsheet injection | Text cells starting with `=`, `+`, `-` or `@` are prefixed with `'` in CSV/Excel exports |
| Secrets | Loaded from environment variables; `SECRET_KEY` has no default; `.env` is git-ignored; production refuses placeholder secrets |
| Error handling | Centralized handlers; unexpected errors return a generic 500 and are logged server-side |
| Logging | No passwords, tokens, amounts or descriptions are logged |
| CORS | Only configured origins, only needed methods and headers |
| Containers | Image runs as a non-root user |

## Known limitations / next steps

* JWTs cannot be revoked before they expire (add refresh tokens and a deny-list if needed).
* No login rate limiting yet (add e.g. `slowapi` or a reverse proxy rule before exposing publicly).
* Serve over HTTPS (reverse proxy such as Caddy/Nginx) in production.
