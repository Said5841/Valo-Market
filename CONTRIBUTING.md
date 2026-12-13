# Contributing to Valo-Market

Thank you for your interest in contributing to **Valo-Market**! Contributions, bug reports, and feature suggestions are welcome.

## Development Setup

1. Fork the repository and clone your fork:
   ```bash
   git clone https://github.com/<your-username>/Valo-Market.git
   cd Valo-Market
   ```

2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   # Linux/macOS:
   source .venv/bin/activate
   # Windows (PowerShell):
   .venv\Scripts\Activate.ps1

   pip install -r requirements.txt -r requirements-dev.txt
   ```

3. Copy `.env.example` to `.env` if you want to run the bot locally against a test Telegram bot token. Never commit `.env`, `data/`, `*.db`, `tokens.json`, or `cookies.json`.

## Running Tests & Linting

Before opening a pull request, make sure tests and linting pass:

```bash
pytest -v
ruff check tests/
```

## Translations (`i18n.py`)

Valo-Market supports four languages: Turkish (`tr`), English (`en`), Spanish (`es`), and German (`de`).

- Whenever you add, rename, or remove a key in `STRINGS`, update **all** supported languages in `i18n.py`.
- The automated test suite verifies key parity across all languages against `DEFAULT_LANGUAGE` (`tr`).

## Pull Request Guidelines

- Keep pull requests focused on a single change or fix.
- Describe the motivation and summary of changes clearly.
- Include or update unit tests when adding new logic or fixing a bug.
- Ensure GitHub Actions CI passes before requesting review.

## Reporting Bugs & Suggesting Features

Use the issue templates under `.github/ISSUE_TEMPLATE/` for bug reports and feature requests. For security issues, see [SECURITY.md](SECURITY.md) instead of opening a public issue.
