# Security policy

## Supported versions

Security fixes are intended for the latest published minor release (currently 0.4.x). This is an early-stage volunteer project with no guaranteed response or fix deadlines.

## Reporting a vulnerability

Use the repository's **Security > Report a vulnerability** option if private vulnerability reporting is enabled:
https://github.com/bunazioapupsic-del/cvs-guardian-local/security

Please describe the affected version, platform, steps to reproduce, and potential impact. Use synthetic examples. Never upload real private spreadsheets, tokens, credentials, or exploit details in public issues. If private reporting is unavailable, open an issue requesting a private contact channel without describing the vulnerability.

## Security model

CSV Guardian processes files locally and does not intentionally transmit spreadsheet contents. The original file is never modified. Exported reports may contain headers and worksheet names. The default private mode excludes cell values; optional masked context reveals equality patterns, and full context exposes selected raw values. Review all exports before sharing. Avoid untrusted workbooks; inspect file sizes before opening. Windows builds are unsigned; review the source and provenance before running them.

Use Clear results to release the active desktop report, and delete exported files separately; this does not securely erase memory, disk or backups.

Automated dependency scans, static analysis and Scorecard provide limited checks, not a guarantee of safety. Review dependency and workflow changes before merging. No automatic merging of dependency updates is configured.
