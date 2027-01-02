# Security Policy

## Reporting a Vulnerability

If you discover a security issue in this repository (e.g., command injection, unsafe privilege handling, leaked credentials, or GitHub Actions misconfiguration), please report it privately via **GitHub Private Vulnerability Reporting** under the **Security** tab of `leonium86/thinkpad` — do **not** open a public issue with exploit details or sensitive data.

## Supply-Chain & Hygiene Practices

- GitHub Actions workflows use least-privilege `permissions`, `persist-credentials: false`, SHA-pinned actions, and environment variables (never direct `${{ ... }}` interpolation inside `run:` blocks).
- Automated CI (`thinkpad-verify --ci`) runs syntax checks, unit tests, palette invariant checks, and secret-pattern scanning on every push and pull request.
- Credentials and machine-local files (`rclone.conf`, `.gitconfig.local`, `hosts.yml`, private keys, `.env`) are excluded via `.gitignore`.
- Privileged scripts (`thinkpad/fancontrol/setup-fancontrol.sh`, `thinkpad/hibernate/setup-hibernate.sh`) are explicitly invoked by the user and support inspection/dry-run modes.
