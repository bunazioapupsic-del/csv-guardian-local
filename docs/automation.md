# Headless CLI in CI and pre-import scripts

The CLI does not import Tkinter. Install with Python 3.10+:

~~~sh
python -m pip install csv-guardian-local
csv-guardian --version
csv-guardian incoming.csv --schema schema.json --output audit.json
~~~

A nonzero status stops the following import step in a shell using &&:

~~~sh
csv-guardian incoming.csv --schema schema.json && python import_data.py
~~~

Exit codes: 0 = clean, 1 = findings, 2 = input/usage error. The report file must not already exist. In CI use a fresh temporary path. The default excludes cell values.

## GitHub Actions example

Add steps to a job with Python already installed, using synthetic or otherwise approved data:

~~~yaml
- name: Install CSV Guardian
  run: python -m pip install csv-guardian-local==0.5.0
- name: Validate before import
  run: csv-guardian incoming.csv --schema schema.json
~~~

Pin a reviewed release, and use a lockfile with hashes for reproducible production installs. Do not upload real spreadsheets or reports with sensitive metadata to public CI logs. The command exits 1 for findings, so the default CI behavior fails the step. No shell tricks are needed.

For a local JSON report, add --output with a new path. For XLSX install the optional Excel extra and use --sheet. For collaboration context, explicitly select columns with --context-column and use --context masked or full; avoid full mode in shared logs. Masking reveals equality patterns and is not anonymization.

Version 0.5.0 commands require that release to be published or installed from the reviewed source.
