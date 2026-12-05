# Security policy

## Reporting a vulnerability

Please **do not** open a public issue for security problems.

Report privately through GitHub: **Security → Report a vulnerability** on this repository (<https://github.com/nawafalrumaihi/bowg/security/advisories/new>). Only the maintainers can see the report. You should get an acknowledgement within a week.

## Scope

BOWG is a research prototype: a read-only FastAPI service that serves public reanalysis data. Relevant reports include anything that lets a request crash the service, read files or data it shouldn't, or make the service misreport its own uncertainty or scope. BOWG stores no user data and has no authentication.

## Supported versions

Only the latest release on `main` is supported.
