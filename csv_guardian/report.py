"""Self-contained, escaped HTML and JSON reports."""
import html
import json
from pathlib import Path


def render_html(report):
    esc = lambda value: html.escape(str(value), quote=True)
    counts = report['issue_counts']
    maximum = max(counts.values(), default=1)
    bars = ''.join(
        f'<div class="bar"><span>{esc(kind)}</span><meter aria-label="{esc(kind)} count" min="0" max="{maximum}" value="{int(count)}">{count}</meter><strong>{count}</strong></div>'
        for kind, count in sorted(counts.items())
    ) or '<p>No issues detected.</p>'
    details = ''.join(
        '<tr><td>' + esc(issue['record']) + '</td><td>' + esc(issue['type']) +
        '</td><td>' + esc(', '.join(f'{k}={v}' for k, v in issue.items() if k not in ('record', 'type'))) + '</td></tr>'
        for issue in report['issues']
    )
    columns = ', '.join(esc(c) for c in report['columns'])
    sheet = '<p>Worksheet: ' + esc(report['sheet']) + '</p>' if 'sheet' in report else ''
    policy = report.get('context_policy', {})
    notice = ('<p><strong>Context mode: ' + esc(policy['mode']) +
              '.</strong> Review before sharing. Masked tokens reveal equality; full context exposes selected values.</p>'
              if policy else '')
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>CSV Guardian Local report</title>
<style>
:root {{ color-scheme: light dark; font: 16px system-ui, sans-serif; }}
body {{ max-width: 960px; padding: 24px; margin: auto; line-height: 1.55; }}
.cards {{ display: flex; gap: 12px; flex-wrap: wrap; }}
.cards div {{ border: 1px solid #888; border-radius: 10px; padding: 16px; min-width: 120px; }}
.cards strong {{ display: block; font-size: 28px; }}
.bar {{ display: grid; grid-template-columns: minmax(90px, 1fr) 2fr 3em; gap: 12px; align-items: center; margin: 9px 0; overflow-wrap: anywhere; }}
meter {{ width: 100%; height: 20px; }} table {{ border-collapse: collapse; width: 100%; }}
th,td {{ padding: 8px; border-bottom: 1px solid #888; text-align: left; overflow-wrap: anywhere; }}
</style></head><body>
<h1>CSV Guardian Local</h1><p>Offline data quality report</p>{sheet}{notice}
<div class="cards"><div>Records<strong>{int(report['rows'])}</strong></div><div>Columns<strong>{len(report['columns'])}</strong></div><div>Issues<strong>{len(report['issues'])}</strong></div></div>
<p>Columns: {columns}</p><h2>Issue breakdown</h2>{bars}
<h2>Details</h2><table><thead><tr><th scope="col">Record</th><th scope="col">Issue</th><th scope="col">Details</th></tr></thead><tbody>{details}</tbody></table>
<p>Reports describe detected issues, not a guarantee of data validity.</p></body></html>"""


def write_report(path, report, *, format='json'):
    if format not in ('json', 'html'):
        raise ValueError('Report format must be json or html')
    content = render_html(report) if format == 'html' else json.dumps(report, ensure_ascii=True, indent=2) + '\n'
    with Path(path).open('x', encoding='utf-8') as stream:
        stream.write(content)
