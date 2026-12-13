# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.x     | :white_check_mark: |

## Security Architecture Notes

- **Passwordless Auth Flow:** Valo-Market does not ask for or store Riot Games passwords in the bot. Users sign in through the official Riot Sign-On (RSO) page and submit the redirect URL.
- **Per-User Data Isolation:** Session files and preferences are isolated per Telegram `chat_id` under `data/users/<chat_id>/` and ignored by Git.
- **Secrets Handling:** Never commit `.env`, `TELEGRAM_BOT_TOKEN`, `cookies.json`, `tokens.json`, or SQLite database files to version control.

## Reporting a Vulnerability

**Please do not open a public GitHub issue for security vulnerabilities.**

Instead, please report them privately via:
- **GitHub Security Advisories:** Open a private draft advisory under the repository's **Security** tab (`Security` -> `Advisories` -> `Report a vulnerability`).

When reporting, please include:
1. A clear description of the vulnerability and potential impact.
2. Steps to reproduce or a minimal proof of concept.
3. Any suggested remediation if known.

We will acknowledge receipt and work toward a fix as quickly as possible.
