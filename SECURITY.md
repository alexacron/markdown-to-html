# Security policy

## Supported versions

Security fixes are provided for the latest released minor version.

## Reporting a vulnerability

Use GitHub's private vulnerability reporting for this repository. If that
feature is unavailable, contact the repository owner privately through their
GitHub profile. Do not include exploit details, malicious documents, or personal
data in a public issue.

Include the affected version, environment, reproduction steps, impact, and any
suggested mitigation. You should receive an acknowledgement within seven days.

## Trust boundaries

Raw HTML and Chromium's `--no-sandbox` mode are disabled by default. The flags
`--allow-raw-html` and `--allow-no-sandbox` are intended only for trusted input
and controlled environments. Remote image URLs are retained but never fetched
by this tool.
