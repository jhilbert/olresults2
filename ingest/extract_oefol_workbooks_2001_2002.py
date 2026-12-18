#!/usr/bin/env python3
"""Export the user's source workbooks verbatim as a reproducible UTF-8 TSV.

Run with a Python environment containing openpyxl.  The regular site build
uses only the checked-in TSV and Python's standard library.
"""
import csv
from pathlib import Path
import openpyxl

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data/review/archived_sources/oefol/supplement-2001-2002'
FIELDS = ['source_file', 'sheet', 'row', 'year', 'discipline', 'title',
          'format', 'category', 'first_or_team', 'last', 'club', 'extra_1', 'extra_2']

def main():
    with (BASE / 'source-rows.tsv').open('w', encoding='utf-8', newline='') as out:
        writer = csv.writer(out, delimiter='\t', lineterminator='\n')
        writer.writerow(FIELDS)
        for filename in ('quelle-2000-2001.xlsx', 'quelle-2002.xlsx'):
            wb = openpyxl.load_workbook(BASE / filename, data_only=True, read_only=True)
            for sheet in wb:
                for number, row in enumerate(sheet.iter_rows(min_col=1, max_col=10, values_only=True), 1):
                    if row[0] in (2001, 2002):
                        writer.writerow([filename, sheet.title, number, *[v if v is not None else '' for v in row]])
    print('Exported 2001/2002 source rows')

if __name__ == '__main__':
    main()
