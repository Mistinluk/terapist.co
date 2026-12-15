# Production and admin access

## 1. Keep the databases separate

| Setting | Development and testing on Railway | Real site |
| --- | --- | --- |
| Git branch for both web and API | `main` | `production` |
| API `ORTAM` | `onizleme` | `uretim` |
| API `SEED_DEMO` | Keep the current setting | `0` or unset |
| API `VERITABANI_URL` | Existing sample database | Separate PostgreSQL database, empty at first launch |

Pushing a branch only publishes code. Accounts, profiles and permissions live in the database selected by the API. Never point the real site at the sample database. A fresh production directory can stay empty until you approve real applications.

1. Keep the current preview services. Create a separate production environment for the web, API, PostgreSQL, Redis and uploaded files. Use the service paths and ports in [RAILWAY.md](RAILWAY.md). Point the production web service's `API_UPSTREAM` at its own API.
2. Start with [the production settings](../backend/.env.production.example). Set a fresh Fernet key and rate limit secret, the database and Redis URLs, `ARAYUZ_SUNUMU=derleme`, the HTTPS web address and trusted hosts including the health check host. Supply your real `VERI_SORUMLUSU`, `AYDINLATMA_SURUMU` and `AYDINLATMA_METNI`. Keep secrets in the service settings. Preserve the keys when redeploying.
3. Run `python scripts/railway_release.py` as the API pre-deploy command and `python scripts/railway_start.py` as the start command. On Railway, a `production` branch reported in `RAILWAY_GIT_BRANCH` requires `ORTAM=uretim`. The real hosts `terapist.co` and `www.terapist.co` also require production mode. Production refuses known sample profiles, including archived fixtures, without erasing them. If that check fails, verify which database the API uses.
4. Before opening the site to users, check `/api/hazir`, confirm `/api/aydinlatma` returns `gelistirme: false` and confirm `/api/uzmanlar` shows zero profiles on a fresh installation. Verify the owner login below. Check backup and restore procedures before collecting real data.

## 2. Set up the owner in the API console

Check which environment you opened. Run **one** of these commands in the API service's private terminal under `/app`. Replace the example address with your own. Run it separately in each environment where you need access.

For a new account, create a dedicated admin and make it the owner in one step.

```sh
/app/.venv/bin/python -m app.cli yonetici --sahip --email you@example.com
```

Enter a password of 14–128 characters twice. Add the secret shown once to your authenticator app. Keep the password and code out of logs and chat.

If you already have a separate admin account with two-step verification, keep your login and make that account the owner.

```sh
/app/.venv/bin/python -m app.cli sahip-yap --email you@example.com
```

Sign in again at `/giris`. Open **Yönetim paneli → Güvenlik ve denetim → Yönetici erişimi** or go to `/yonetim?sekme=erisim`. Only a dedicated owner can manage access in the panel. Other admins cannot create more admins.

## 3. Give a person access

- **New admin account** — Under **Yeni yönetici davet et**, enter their email. Copy the link and share it privately with the intended person. The app does not send email. The link works once for that address, expires after 24 hours and can be canceled. They set their own password and authenticator.
- **Existing therapist** — Under **Mevcut uzmana yetki ver**, enter their exact profile username. Check the username before confirming. The account must be active with an approved, verified profile and two-step verification. They can now switch between **Çalışma alanım** and **Yönetim paneli**. Their messages still use their therapist identity. A different admin must review changes to their own credentials.
- **Server console** — Create a separate admin directly with `/app/.venv/bin/python -m app.cli yonetici --email admin@example.com`. Omit `--sahip` so the new admin cannot delegate access. For an existing verified therapist or a disabled admin, use `/app/.venv/bin/python -m app.cli yetki-ver --email account@example.com`.

## 4. Remove access

Use the removal button in **Yöneticiler** or run `/app/.venv/bin/python -m app.cli yetki-al --email account@example.com`. A therapist keeps their account, profile and practice panel. A dedicated admin's login is disabled. Access changes sign the affected account out of all sessions.

To remove someone's ownership, run `/app/.venv/bin/python -m app.cli sahipligi-al --email you@example.com` from the server. This cancels their pending admin invitations and leaves them as an ordinary administrator. Use `yetki-al` afterwards to disable their login too.

## How the code works, in order

1. [The database migration](../backend/migrations/versions/2107cd39ab61_yonetici_erisimi.py) adds `ek_yonetici` and `yonetim_sahibi`. Both default to false. Existing roles and profiles stay in place.
2. [The console](../backend/app/cli.py) sets up the owner. [The API](../backend/app/api/admin_access.py) restricts access changes to owners. The invitation table stores the token hash. Accepting the link consumes the invitation in the same transaction that creates the account.
3. For an existing therapist, [yetki_ver](../backend/app/admin_access.py) sets `ek_yonetici = True` and keeps `rol = "uzman"`. [The permission check](../backend/app/security.py) uses the account's current rights on each request.
4. [Sign-in](../backend/app/api/auth.py) returns the permissions. [The navigation](../frontend/src/App.tsx) shows the permitted panels. [AdminAccess](../frontend/src/components/AdminAccess.tsx) handles grants, invitations and revocations.
5. Run `python -m pytest -q tests/test_admin_access.py tests/test_admin_cli.py tests/test_production_data.py` inside the backend virtual environment from `backend`. Run `pnpm test` from `frontend`.
