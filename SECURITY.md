# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| 1.x (stable) | Full security patches |
| 0.x (pre-release) | Critical security issues only |

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub issues.**

Instead, send an email to **security@symph.sh**.

You should receive a response within 72 hours. If you do not, please follow up.

### What to include

- Type of issue (buffer overflow, SQL injection, cross-site scripting, etc.)
- Full paths of source files related to the issue
- Steps to reproduce
- Proof of concept (if available)
- Impact assessment

### What to expect

- We will acknowledge receipt within 72 hours
- We will confirm the issue and determine affected versions
- We will develop and test a fix
- We will release a security patch (or advisory if we cannot fix)
- We will credit you in the release notes (unless you prefer anonymity)

## Security Best Practices

When self-hosting Symph:

1. **Keep your installation updated** — subscribe to GitHub releases
2. **Use a reverse proxy** (Caddy recommended) with HTTPS
3. **Enable authentication** if exposing Symph to the internet
4. **Restrict network access** to your media library storage
5. **Review plugin code** before installing third-party plugins
6. **Use strong secrets** — Symph auto-generates them, but you can override

## Responsible Disclosure

We ask that you follow responsible disclosure practices:

- Notify us privately before publishing any details
- Give us reasonable time to address the issue
- Do not exploit the vulnerability
- Do not access or modify user data without permission
