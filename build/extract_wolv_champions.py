#!/usr/bin/env python3
"""Extract WOLV's published general-class long-distance lists.

Keep raw source cells, including the 1981 tied first place; do not infer IDs.
"""
import hashlib
import json
import re
from pathlib import Path
import pdfplumber

ROOT = Path(__file__).resolve().parent.parent
archive = ROOT / 'data/review/archived_sources'
sources = [('h', 'H 21-', 'http://www.wolv.at/docs/landesmeisterH.pdf'),
           ('d', 'D 19-', 'http://www.wolv.at/docs/landesmeisterD.pdf')]
result = []
for suffix, category, url in sources:
    path = archive / f'wolv-landesmeister-{suffix}.pdf'
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with pdfplumber.open(path) as pdf:
        tables = [t for page in pdf.pages for t in page.extract_tables()]
    table = next(t for t in tables if t and t[0] and 'Jahr' in (t[0][0] or ''))
    for row in table[1:]:
        if not row or not re.fullmatch(r'\d{4}', (row[0] or '').strip()):
            continue
        year = int(row[0])
        if year < 1972:
            continue  # PDF explicitly excludes 1971 from WOLV championships.
        result.append({'year': year, 'category': category, 'location': row[1],
                       'gold': row[2], 'silver': row[3], 'bronze': row[4],
                       'note': row[5] if len(row) > 5 else '',
                       'source_url': url, 'sha256': digest})
# Independently compare the gold totals printed in the WOLV medal overview.
with pdfplumber.open(archive / 'wolv-landesmeister-med.pdf') as pdf:
    overview = [page.extract_text() or '' for page in pdf.pages]
for index, (_, category, _) in enumerate(sources):
    totals = re.search(r'(?m)^\s*(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s*$', overview[index])
    if not totals:
        raise ValueError(f'{category}: no readable totals in WOLV medal overview')
    printed_gold = int(totals.group(1))
    extracted_gold = sum(len(row['gold'].splitlines()) for row in result
                         if row['category'] == category and row['gold']
                         and 'keine wertung' not in row['gold'].lower())
    if extracted_gold != printed_gold:
        raise ValueError(f'{category}: {extracted_gold} gold titles vs WOLV overview {printed_gold}')
print(json.dumps(result, ensure_ascii=False))
