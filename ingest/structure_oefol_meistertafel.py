#!/usr/bin/env python3
"""Structure a pinned ÖFOL Meistertafel snapshot without joining OLResults.

One title is a source award; a team has multiple source members. Every source
row remains inspectable, including headings and rows that cannot be classified.
"""
import argparse
import csv
import hashlib
import html
import io
import json
import re
from pathlib import Path
from parse_oefol_meistertafel import parse, SOURCE_URL

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'data/review/archived_sources/oefol/meistertafel-2026-11-22.html'
OUT = ROOT / 'site/oefol/meistertafel.json'
SOURCE_SHA256 = '0bd215192f8c15da76062c1c47144a52f488af812e3de910728e58130651cb7d'
SNAPSHOT_2026 = ROOT / 'data/review/archived_sources/oefol/meistertafel-2026-11-25.html'
SHA256_2026 = 'c0423643da0e44dcfb117f8d2547065b255201002628b0b1c3420576ed92d0ea'
SUPPLEMENT_DIR = ROOT / 'data/review/archived_sources/oefol/supplement-2026-12-03'
SPORTJAHRBUCH_DIR = ROOT / 'data/review/archived_sources/oefol/sportjahrbuch-2001-2002'
HISTORIC_XLSX_DIR = ROOT / 'data/review/archived_sources/oefol/supplement-2001-2002'
HISTORIC_XLSX_SHA256 = {
    'quelle-2000-2001.xlsx': 'dbb926265801cb5c00c7fd2eb5e9f295d3bc08419870b3f9d1adacd1343cfd9e',
    'quelle-2002.xlsx': '3378a2e5e3ba1acdc68981827432636e62bbfda97047d6cfaf9674e2403c4158',
}
SPORTJAHRBUCH_SHA256 = {
    2001: 'b168efa802fcf633bc6c9f3241f60e612979e2de9e241676045eeaf7a84ce1a7',
    2002: 'dc2e4e521aa3e2189a8788e1d04b0ea5d37db2ce40b5738602db14f45663533a',
}
SUPPLEMENTS = {
    '16-OL-Meistertafel-2019-2022-12-13.csv': '8f00cd3f2106b78a42180bd273d9e32d664fd1d91c57edc8c7b4fc13bdbe778f',
    '17-MTBO-Meistertafel-2019-2022-12-13.csv': '1318b173e7d949a1e286c045aa803dc9d91dbac113e1ec22a17ebbaed0aa471c',
    '18-Ski-O-Meistertafel-2019-2022-12-13.csv': 'fe193308e68b96e018d518086055b2882f32c0aa909ed11dbe2d60719f81ad71',
    'meister_2021.docx': '7f19a1f378b44f0342026997763df60b739f9c33860a3db105b6186cc6401096',
    'meister_2022.docx': 'e4f07a2b3d5760939eceb5cd735bfeb54d68042007a81fb5cb24ccfd20a375ab',
}
CLASS = re.compile(r'^(?:D|H|DH|D/H|H/D|H\+D|D\+H|Mixed)\s*(?:[-–]?\d|Elite|Allg)', re.I)
TITLE = re.compile(r'(?:staats)?meister', re.I)
SECTION = re.compile(r'^(?:ol|mtb[ -]?o|ski[ -]?o(?:l)?)(?:\s+\d{4})?$', re.I)
FORMATS = re.compile(r'^(?:sprint(?:-ol)?|mittel(?:distanz)?|lang(?:distanz|strecken-ol)?|ol[ -]lang(?:distanz)?|tag-ol|ol|nacht(?:-ol)?|staffel|mannschaft|mixed.*staffel|knock.?out(?: sprint)?|massenstart|verfolgung|ultralang|(?:ol|marathon)[ -]marathon|marathon-ol|mtb[ -]?o.*|ski[ -]?o(?:l)?.*)$', re.I)
EMPTY = re.compile(r'^(?:(?:\d{4}\s+)?nicht\s+(?:vergeben|ausgetragen)|keine(?:r|s)?\s+wertung|kein(?:e|er)?\s+meister(?:in)?)$', re.I)

# The 2021/2022 source prints these team members without any separator.
# Explicitly reviewed strings, not a general two-words-per-person assumption:
# names such as "Rose Marie Reindl" must remain a single person.
UNDELIMITED_TEAMS = '''
Cleo Machold|Matilda Buschek|Anna Skern
Jonas Ochenbauer|David Kaltenbacher|Tobias Kaltenbacher
Maria Beck|Mika Asenbauer|Sona Asenbauer
Linus Dobler|Nikolas Hinterplattner|Oskar Hinterplattner
Claudia Bonek|Barbara Kastner|Marina Skern
Pierre Kaltenbacher|Markus Plohn|Stephan Seeböck
Ingrid Adenstedt|Elisabeth Knapp|Hedi Berger
Emanuel Braun|Georg Wittberger|Michael Stockmayer
Ernst Bonek|Roland Arbter|Peter Bonek
Camilla Aigmüller|Charlotte Brischnik|Moritz Greiner
Thomas Hudax|Karin Leonhardt|Matthias Leonhardt
Peter Bonek|Barbara Kastner|Ferri Gassner
Mika Asenbauer|Sona Asenbauer|Anna Skern
Lukas Frohner|Michael Fuchs|Florian Kummerer
Anika Gassner|Tina Tiefenböck|Lina Buchberger
Martin Binder|Klaus Schgaguler|Felix Meizer
Barbara Kastner|Claudia Bonek|Marina Skern
Bernd Bäuchler|Pierre Kaltenbacher|Markus Plohn
Günther Kroupa|Wolfgang Waldhäusl|Boris Kastner-Jirka
Roland Arbter|Josef Zapletal|Frederic Genevois
Hannah Winkler|Laura König|Flora Aigmüller
Marina Skern|Christine Calvet|Barbara Kastner
Manuela Hlosta|Riki Tiefenböck|Vera Arbter
Jacopo Stöcher|Kiara-Sophie Piskorz|Simon Ballik
Jasmina Gassner|Nicolas Kastner|Jannis Bonek|Ylvi Kastner
Pierre Kaltenbacher|Anita Seeböck|Markus Plohn
Wolfgang Waldhäusl|Barbara Kastner|Ferri Gassner
Charlotte Brischnik|Eva Monsberger|Carola Koren
David Kaltenbacher|Jonas Ochenbauer|Niklas Ochenbauer
Jasmina Gassner|Tina Tiefenböck|Ylvi Kastner
Leon Ebster|Robert Merl|Christian Wartbichler
Christine Calvet|Marina Skern|Barbara Kastner
Jürgen Egger|Herwig Allwinger|Andreas Pölzl
Martin Brantner|Michael Stockmayer|Georg Wittberger
Claus Hermann|Valentin Pidner|Franz Ponweiser
'''
TEAM_NAMES = {' '.join(line.split('|')): line.split('|')
              for line in UNDELIMITED_TEAMS.strip().splitlines()}
# The source put the first part of the club into the name cell.
TEAM_NAMES['Pierre Kaltenbacher Markus Plohn HSV'] = ['Pierre Kaltenbacher', 'Markus Plohn']


def discipline(label, current=None):
    text = label.lower().replace(' ', '').replace('-', '')
    if text.startswith('mtbo'):
        return 'MTBO'
    if text.startswith('skio'):
        return 'Ski-O'
    if text == 'ol' or re.fullmatch(r'ol\d{4}', text):
        return 'OL'
    return current


def team_format(fmt):
    return bool(re.search(r'staffel|mannschaft', fmt or '', re.I))


def cells(row):
    return [c['text'] for c in row['cells']]


def member_names(value, fmt):
    value = value.strip().strip(',').strip()
    if team_format(fmt):
        value = re.sub(r'(?<=\w)\.\s+(?=[A-ZÄÖÜ][a-zäöüß]+\s)', ', ', value)
    pieces = [part.strip() for part in re.split(r'\s*,\s*|\s+und\s+|\s+/\s+', value) if part.strip()]
    if len(pieces) > 1 and (team_format(fmt) or re.search(r'nacht', fmt or '', re.I)
                            or all(len(p.split()) >= 2 for p in pieces)):
        return [name for piece in pieces for name in TEAM_NAMES.get(piece, [piece])]
    if team_format(fmt) and value in TEAM_NAMES:
        return TEAM_NAMES[value][:]
    return [value] if value else []


def gender_from_source(title, category, fmt=None):
    cat = (category or '').strip()
    if re.search(r'mixed', fmt or '', re.I) or re.match(r'^(?:DH|D/H|H/D|H\+D|D\+H|Mixed)', cat, re.I) or re.search(r'Meister(?:Innen|\*innen)', title):
        return 'mixed'
    if re.match(r'^D(?:\s|\d|-)', cat, re.I): return 'female'
    if re.match(r'^H(?:\s|\d|-)', cat, re.I): return 'male'
    if re.search(r'meisterin', title, re.I): return 'female'
    if re.search(r'meister', title, re.I) and 'meisterschaft' not in title.lower(): return 'male'
    return None


def structure(raw, expected_sha=SOURCE_SHA256, only_year=None):
    parsed = parse(raw)
    if hashlib.sha256(raw).hexdigest() != expected_sha:
        raise ValueError('Source snapshot changed: review and repin before replacing the data')
    awards, source_rows = [], []
    for table in parsed['tables']:
        if only_year is not None and table['year'] != only_year:
            continue
        year, disc, fmt, current, section_conflict = table['year'], None, None, None, None
        rowspans = {}
        for row in table['rows']:
            raw_cells = cells(row)
            # Some historical HTML declares a rowspan that extends into the
            # next explicit title (e.g. 2014 Mannschaft). A real new title is
            # authoritative; do not prepend stale inherited cells to it.
            if raw_cells and len(raw_cells) >= 3 and (TITLE.search(raw_cells[0]) or CLASS.match(raw_cells[0])):
                rowspans.clear()
            # Expand HTML rowspans while keeping the original cells below.
            expanded, col = [], 0
            for cell in row['cells']:
                while col in rowspans:
                    value, remaining = rowspans[col]
                    expanded.append(value)
                    rowspans[col] = (value, remaining - 1)
                    if remaining == 1: del rowspans[col]
                    col += 1
                expanded.append(cell['text'])
                span = int(cell.get('rowspan', '1'))
                if span > 1: rowspans[col] = (cell['text'], span - 1)
                col += 1
            while col in rowspans:
                value, remaining = rowspans[col]
                expanded.append(value)
                rowspans[col] = (value, remaining - 1)
                if remaining == 1: del rowspans[col]
                col += 1
            source_id = f"{table['table_id']}:{row['source_row']}"
            rec = {'id':source_id, 'year':year, 'cells':row['cells'], 'kind':'unclassified', 'award_id':None}
            source_rows.append(rec)
            x = expanded + [''] * (8 - len(expanded))
            first = x[0].strip()
            if first == 'Bearbeiten':
                rec['kind'] = 'editorial'; continue
            if first == str(year) and not any(x[1:]):
                rec['kind'] = 'year_heading'; continue
            # Spreadsheet-shaped 1991–94 rows and 1995–98 rows.
            tabular8 = first == str(year) and x[2] in ('Meisterschaft','Staatsmeisterschaft')
            tabular6 = first in ('Meisterschaft','Staatsmeisterschaft') and bool(x[1])
            if tabular8 or tabular6:
                if tabular8:
                    disc0, title0, format0, cat, given, family, club = x[1:8]
                    d = discipline(disc0)
                else:
                    title0, format0, cat, given, family, club = x[:6]
                    d = discipline(format0, disc or 'OL')
                state = 'ÖSTM' if title0 == 'Staatsmeisterschaft' else 'ÖM'
                # A combined surname+club in a single cell cannot be split safely.
                ambiguous = bool(given and family and not club and len(family.split()) > 1)
                name = ' '.join(v for v in (given, family) if v).strip()
                if not name or EMPTY.match(name):
                    rec['kind']='no_named_winner'; current=None; continue
                current = {'id':source_id, 'year':year, 'discipline':d, 'format':format0 or None,
                    'category':cat or None, 'title_type':state, 'title_text':title0,
                    'gender':gender_from_source(title0, cat, format0),
                    'club':club or None, 'members':[], 'source_rows':[source_id],
                    'notes':['name_or_club_ambiguous'] if ambiguous else []}
                current['printed_names'] = name
                names = member_names(name, format0)
                current['members'].extend({'name':n.strip(), 'source_row':source_id} for n in names if n.strip())
                awards.append(current); rec.update(kind='award',award_id=source_id); continue
            # Section headings may carry a contradictory source year. Preserve it,
            # but do not let an apparent typo silently overwrite table year.
            nonempty = [v for v in raw_cells if v]
            if SECTION.fullmatch(first) and len(nonempty) == 1:
                found_year = re.search(r'\b(?:19|20)\d{2}\b', first)
                if found_year or disc is None:
                    disc, fmt, current = discipline(first, disc), (first if first.lower() == 'ol' else None), None
                    rec['kind'] = 'discipline_heading'
                    section_conflict = first if found_year and int(found_year.group()) != year else None
                    if section_conflict: rec['year_conflict'] = True
                    continue
            if first and FORMATS.fullmatch(first) and any(re.search(r'\babgesagt\b', v, re.I) for v in x[1:]):
                disc, fmt, current = discipline(first, disc or 'OL'), first, None
                rec['kind'] = 'cancelled_format'; continue
            header = bool(first and FORMATS.fullmatch(first) and
                          (len(nonempty) == 1 or (len(x)>1 and x[1].lower() == 'kategorie')))
            if header:
                disc, fmt, current = discipline(first, disc or 'OL'), first, None
                rec['kind'] = 'format_heading'; continue
            # The page sometimes contains presentation labels without a result.
            if first and TITLE.search(first) and not any(x[1:]):
                rec['kind'] = 'section_heading'; current = None; continue
            if (current and len(raw_cells) < len(expanded) and raw_cells
                    and not TITLE.search(raw_cells[0]) and not CLASS.match(raw_cells[0])
                    and TITLE.search(first)):
                name = x[2].strip()
                if name and not EMPTY.match(name):
                    current['members'].extend({'name':n, 'source_row':source_id,
                                               'club':x[3] or None} for n in member_names(name, fmt))
                    current['source_rows'].append(source_id)
                    rec.update(kind='continuation',award_id=current['id']); continue
            is_title = bool(TITLE.search(first))
            is_class = bool(CLASS.match(first))
            if is_title or is_class:
                title_text = first
                title_type = 'ÖSTM' if re.search('staatsmeister', first, re.I) else 'ÖM'
                if is_class:
                    cat = first
                    # Historical layouts use first name, surname, club in columns 2–4.
                    if x[2] and x[3]: name, club = ' '.join((x[1],x[2])).strip(), x[3]
                    elif x[1] and x[3]: name, club = x[1], x[3]
                    else: name, club = x[1], x[2] or None
                else:
                    cat = x[1]
                    # Older state champion tables omit the category column:
                    # title | given name | surname | club (plus empty cells).
                    # Do not interpret a given name as an age category.
                    omitted_category = bool(re.search(r'staatsmeister', first, re.I)
                        and cat and not re.search(r'\d|elite|klasse|damen|herren|mixed', cat, re.I)
                        and x[2] and x[3] and not x[4])
                    if omitted_category:
                        name, club, cat = ' '.join((x[1], x[2])), x[3], ''
                    if not cat:
                        match = re.search(r'\b((?:bis|ab)\s*\d+|\d+\s+bis\s+\d+)',first,re.I)
                        cat = match.group(1) if match else ''
                    # 2025 uses separate given/surname columns; prior 5-cell
                    # layouts usually leave the final cell empty or use it for notes.
                    if omitted_category:
                        pass
                    elif len(expanded) == 5 and x[4] and x[4].lower() not in ('(ex aequo)','ex aequo'):
                        if x[3]: name, club = ' '.join(v for v in (x[2],x[3]) if v), x[4]
                        else: name, club = x[2], x[4]
                    else: name, club = x[2], x[3]
                if not name or EMPTY.match(name) or EMPTY.match(' '.join(v for v in (name,club) if v)):
                    rec['kind']='no_named_winner'; current=None; continue
                current = {'id':source_id, 'year':year, 'discipline':disc, 'format':fmt,
                    'category':cat or None, 'title_type':title_type, 'title_text':title_text,
                    'gender':gender_from_source(title_text, cat, fmt),
                    'club':club or None, 'members':[], 'source_rows':[source_id], 'notes':[]}
                if is_class: current['notes'].append('title_type_from_category_table')
                if section_conflict: current['notes'].append('section_year_conflict:' + section_conflict)
                # Team lists use commas/"und" for distinct members. Retain the
                # complete printed string as well as the reversible split.
                pieces = member_names(name, fmt)
                # Some cells repeat the separately recorded club after the
                # winner's name, including in ex-aequo rows. Strip only an
                # exact matching club suffix, never infer a club from a name.
                if club:
                    suffix = ' ' + club.strip()
                    cleaned = [p[:-len(suffix)].strip() if p.endswith(suffix)
                               and len(p[:-len(suffix)].split()) >= 2 else p for p in pieces]
                    if cleaned != pieces:
                        current['notes'].append('club_repeated_in_name_cell')
                    pieces = cleaned
                current['members'] = [{'name':p.strip(), 'source_row':source_id} for p in pieces if p.strip()]
                if year == 2026 and len(pieces) == 1 and len(expanded) == 5 and x[2] and x[3] and x[4]:
                    current['members'][0]['display_name'] = f'{x[2]} {x[3].upper()}'
                current['printed_names'] = name
                if source_id == 'tablepress-55:row-33' and year == 1977 and fmt == 'Staffel':
                    current['source_title_type'] = current['title_type']
                    current['title_type'] = 'ÖSTM'
                    current['notes'].append('title_type_corrected_user_confirmation_2026-11-27')
                if source_id in {'tablepress-80:row-279', 'tablepress-80:row-280'} and year == 2026 and fmt == 'Mixed Sprint Staffel' and cat == 'über 45':
                    # User accepts ÖM for both legs of this DH45 team; retain
                    # the source's ÖSTM designation for a later source check.
                    current['source_title_type'] = current['title_type']
                    current['title_type'] = 'ÖM'
                    current['notes'].append('title_type_corrected_user_assessment_2026-11-27')
                if source_id in {'tablepress-80:row-277', 'tablepress-80:row-278'} and year == 2026 and fmt == 'Mixed Sprint Staffel' and cat == 'U17':
                    # Later user-provided screenshot of the official table
                    # corrects the archived ÖSTM label to ÖM for both members.
                    current['source_title_type'] = current['title_type']
                    current['title_type'] = 'ÖM'
                    current['notes'].append('title_type_corrected_later_source_screenshot')
                if source_id == 'tablepress-7:row-194' and year == 2022 and name == 'Katja Walther':
                    # The official Ski-O Sprint result lists Damen ab 35;
                    # the Meistertafel has both the age direction and gender wrong.
                    current['source_category'] = current['category']
                    current['source_gender'] = current['gender']
                    current['category'] = 'ab 35'
                    current['gender'] = 'female'
                    current['category_evidence_url'] = 'https://anne-cdn.oefol.at/public/legacy/event_3615_erg190222.html'
                    current['notes'].append('category_corrected_from_official_result')
                if year == 2026 and club and club.endswith(' (nicht in der Ergebnisliste)'):
                    current['source_club'] = club
                    current['club'] = club.removesuffix(' (nicht in der Ergebnisliste)')
                    current['notes'].append('source_note:nicht in der Ergebnisliste')
                if source_id == 'tablepress-9:row-232' and not club and name == 'Maria Hauser':
                    # The club's own 2024 season report identifies this exact
                    # Ski-O D15-17 sprint championship as a Naturfreunde Kitzbühel title.
                    current['source_club'] = None
                    current['club'] = 'Naturfreunde Kitzbühel'
                    current['club_evidence_url'] = 'https://kitzbuehel.naturfreunde.at/berichte/2024/bericht-ski-orientierung-2024/'
                    current['notes'].append('club_from_corroborating_source')
                if source_id == 'tablepress-26:row-186' and club == 'NF V,' and name == 'Helena Reinisch':
                    current['source_club'] = club
                    current['club'] = 'NF Villach'
                    current['notes'].append('club_inferred_from_user_confirmation')
                if source_id == 'tablepress-15:row-278' and club == 'Kitzbühel' and name == 'Lisa KRIMBACHER':
                    current['source_club'] = club
                    current['club'] = 'NF Kitzbühel'
                    current['notes'].append('club_inferred_same_person_same_season_and_sport')
                if source_id == 'tablepress-26:row-80' and club == 'NF Villach' and name == 'Vera Arbter':
                    current['source_club'] = club
                    current['club'] = 'NF Wien'
                    current['notes'].append('club_inferred_same_person_same_season_and_sport')
                if source_id == 'tablepress-10:row-106' and name.endswith('Plohn HSV') and club == 'OL Wr. Neustadt':
                    current['club'] = 'HSV OL Wr. Neustadt'
                    current['notes'].append('club_split_across_name_and_club_cells')
                awards.append(current); rec.update(kind='award',award_id=source_id); continue
            # Multi-row teams and rowspan-based ex-aequo winners.
            continuation = None
            continuation_club = None
            if current:
                if len(raw_cells) < len(expanded) and len(raw_cells) <= 2:
                    continuation = raw_cells[0] if raw_cells else None
                elif not first and x[2]:
                    continuation = x[2]
                    continuation_club = x[3] or None
                elif first and len(nonempty) <= 2 and not FORMATS.fullmatch(first):
                    continuation = first
                    if (len(nonempty) == 1 and re.match(r'^(?:Naturfreunde|NF\b|OLC\b|HSV\b|OC\b|ASKÖ\b|SU\b|WAT\b)', first, re.I)
                            and current['members'] and not current['members'][-1].get('club')):
                        if not current['club'] and len(current['members']) > 1:
                            current['club'] = first
                            current['notes'].append('club_from_team_continuation')
                        else:
                            current['members'][-1]['club'] = first
                        current['source_rows'].append(source_id)
                        rec.update(kind='club_continuation',award_id=current['id']); continue
                    if len(nonempty) == 2 and not current['club']:
                        current['club'] = nonempty[1]; current['notes'].append('club_from_team_continuation')
            if continuation and not EMPTY.match(continuation):
                current['members'].extend({**{'name':n, 'source_row':source_id},
                                           **({'club':continuation_club} if continuation_club else {})}
                                          for n in member_names(continuation, fmt))
                current['source_rows'].append(source_id)
                rec.update(kind='continuation',award_id=current['id']); continue
    # User-confirmed corrections are pinned to source row, year, discipline,
    # format, category and original title, leaving source rows untouched.
    corrections = {
        'tablepress-55:row-32': (1977, 'Staffel', 'ab 17', 'ÖM', 'ÖSTM'),
        **{f'tablepress-45:row-{n}': (1987, 'OL', category, 'ÖSTM', 'ÖM')
           for n, category in ((19, 'ab 45'), (20, 'ab 45'), (21, 'ab 50'), (22, 'ab 55'))},
        **{f'tablepress-{table}:row-{row}': (year, 'Nacht-OL', 'H 45', 'ÖSTM', 'ÖM')
           for year, table, row in ((1991,41,49), (1992,40,50), (1993,39,51),
                                    (1994,38,73), (1995,37,77), (1996,36,72),
                                    (1997,35,79), (1998,34,72))},
    }
    for award in awards:
        correction = corrections.get(award['id'])
        if not correction: continue
        year, fmt, category, old, new = correction
        if (award['year'], award['discipline'], award['format'], award['category'], award['title_type']) != (year, 'OL', fmt, category, old):
            raise ValueError(f"Titelkorrektur passt nicht mehr zur Quelle: {award['id']}")
        award['source_title_type'] = old
        award['title_type'] = new
        award['notes'].append('title_type_corrected_user_confirmation_2026-12-06')
    return {'schema_version':1,'source_url':SOURCE_URL,'source_sha256':expected_sha,
            'source_snapshot':'data/review/archived_sources/oefol/meistertafel-2026-11-22.html',
            'scope':'Quellenabschrift; keine OLResults-Personenverknüpfung oder automatische Vergabe.',
            'official_clubs':json.loads((ROOT / 'data/official_clubs.json').read_text()),
            'awards':awards,'source_rows':source_rows}


def imported_csv_2019(filename, raw):
    """Adapt the supplied TablePress export, preserving rows and team grain."""
    rows = list(csv.reader(io.StringIO(raw.decode('utf-8-sig')), delimiter=';'))
    output = ['<details><summary>2019</summary><table id="tablepress-supplement-' + filename[:2] + '">']
    fmt = ''
    for number, row in enumerate(rows, 1):
        row = [html.unescape(re.sub(r'<[^>]+>', '', value)).strip() for value in row]
        row += [''] * (4-len(row))
        if not any(row): continue
        if FORMATS.fullmatch(row[0]): fmt = row[0]
        names = [x.strip() for x in row[2].splitlines() if x.strip()]
        clubs = [x.strip() for x in row[3].splitlines() if x.strip()]
        if len(names) > 1 and not team_format(fmt) and not re.search(r'nacht', fmt, re.I):
            if len(clubs) != len(names):
                raise ValueError(f'Cannot safely split tied winners: {filename} row {number}')
            entries = [[row[0], row[1], n, c] for n, c in zip(names, clubs)]
        else:
            entries = [[row[0], row[1], ', '.join(names), row[3]]]
        for i, entry in enumerate(entries):
            output.append(f'<tr class="row-{number}-{i}">' + ''.join('<td>'+html.escape(v)+'</td>' for v in entry) + '</tr>')
    output.append('</table></details>')
    synthetic = ''.join(output).encode()
    data = structure(synthetic, hashlib.sha256(synthetic).hexdigest(), only_year=2019)
    if any(row['kind'] == 'unclassified' for row in data['source_rows']):
        raise ValueError(f'Unclassified source rows in {filename}: '+str([r for r in data['source_rows'] if r['kind']=='unclassified']))
    for row in data['source_rows']:
        number = int(re.search(r':row-(\d+)-\d+$', row['id']).group(1))
        row['original_csv_record'] = number
        row['original_csv_cells'] = rows[number-1]
        row['source_snapshot'] = str((SUPPLEMENT_DIR / filename).relative_to(ROOT))
    for award in data['awards']:
        award['source_snapshot'] = str((SUPPLEMENT_DIR / filename).relative_to(ROOT))
        award['notes'].append('user_supplied_oefol_source_2019')
    return data


def combined_data():
    original = structure(SNAPSHOT.read_bytes())
    latest = structure(SNAPSHOT_2026.read_bytes(), SHA256_2026, only_year=2026)
    if not latest['awards'] or any(a['year'] != 2026 for a in latest['awards']):
        raise ValueError('2026 source section missing or invalid')
    if any(r['kind'] == 'unclassified' for r in latest['source_rows']):
        raise ValueError('Unclassified 2026 source rows require review')
    original['awards'] = latest['awards'] + original['awards']
    original['source_rows'] = latest['source_rows'] + original['source_rows']
    original['additional_sources'] = [{'year':2026, 'source_url':SOURCE_URL,
        'source_snapshot':str(SNAPSHOT_2026.relative_to(ROOT)), 'source_sha256':SHA256_2026}]
    for filename, checksum in SUPPLEMENTS.items():
        raw = (SUPPLEMENT_DIR / filename).read_bytes()
        if hashlib.sha256(raw).hexdigest() != checksum:
            raise ValueError(f'Supplement changed: {filename}')
        original['additional_sources'].append({'year':2019 if filename.endswith('.csv') else int(filename[8:12]),
            'source_snapshot':str((SUPPLEMENT_DIR / filename).relative_to(ROOT)), 'source_sha256':checksum,
            'role':'Vergleichsquelle' if filename.startswith(('16-', 'meister_')) else 'Meistertafel-Ergänzung'})
        if filename.startswith(('17-', '18-')):
            extra = imported_csv_2019(filename, raw)
            existing = {a['discipline'] for a in original['awards'] if a['year'] == 2019}
            if any(a['discipline'] in existing for a in extra['awards']):
                raise ValueError(f'2019 discipline already present; reconcile before import: {filename}')
            at = max(i for i, award in enumerate(original['awards']) if award['year'] == 2019) + 1
            original['awards'][at:at] = extra['awards']
            row_at = max(i for i, row in enumerate(original['source_rows']) if row['year'] == 2019) + 1
            original['source_rows'][row_at:row_at] = extra['source_rows']
    # The user's 2026 workbooks replace the provisional yearbook transcription.
    # Row numbers are retained so every imported award is traceable to Excel.
    for filename, checksum in HISTORIC_XLSX_SHA256.items():
        path = HISTORIC_XLSX_DIR / filename
        if hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
            raise ValueError(f'Source workbook changed: {filename}')
        original['additional_sources'].append({'year': 2001 if '2000-2001' in filename else 2002,
            'source_snapshot': str(path.relative_to(ROOT)), 'source_sha256': checksum,
            'role': 'Vom Nutzer bereitgestellte ÖM-Quelle'})
    raw_tsv = HISTORIC_XLSX_DIR / 'source-rows.tsv'
    if hashlib.sha256(raw_tsv.read_bytes()).hexdigest() != 'e88b998feb9700b986dc8f73975234499e13c719e9a0bb2c64c69b368b98d5aa':
        raise ValueError('Historical workbook export changed; recheck source transcription')
    with raw_tsv.open(encoding='utf-8', newline='') as f:
        entries = list(csv.DictReader(f, delimiter='\t'))
    seen = set()
    for entry in entries:
        year = int(entry['year'])
        # Two senior night classes are mislabeled Staatsmeisterschaft in the
        # supplied workbooks. The contemporary yearbooks identify both as ÖM.
        senior_night = (year, entry['sheet'], entry['row']) in {
            (2001, 'Tabelle1', '225'), (2002, 'Tabelle1', '87')}
        if entry['title'] != 'Meisterschaft' and not senior_night:
            continue
        # These are already present as ÖSTM, despite the workbook's ÖM label.
        category = entry['category'].strip()
        fmt = entry['format'].strip()
        if ((year, fmt, category) in {(2001,'Sprint','D 19 E'), (2001,'Sprint','H 21 E'),
                                      (2002,'Sprint','D 19 E'), (2002,'Sprint','H 21 E'),
                                      (2002,'Ski-O Sprint','D 19')}):
            continue
        ski_sprint_state = (year, fmt, category) in {
            (2001, 'Ski-O Sprint', 'D 19'), (2001, 'Ski-O Sprint', 'H 19')}
        first, last = entry['first_or_team'].strip(), entry['last'].strip()
        if not first and not last:
            continue  # The workbook leaves eight 2001 Ski-O classes blank.
        disc = {'OL':'OL', 'Ski-O':'Ski-O', 'MTB-O':'MTBO'}[entry['discipline']]
        format_name = {'OL':'Tag-OL', 'OL-lang':'Langstrecken-OL', 'MTB-O':'MTBO'}.get(fmt, fmt)
        if re.fullmatch(r'[DH] (?:35|40|45|50|55|60|65|70|75|80)', category):
            category += '-'
        is_team = team_format(format_name)
        names = [x.strip() for x in first.split(',') if x.strip()] if not last else [f'{first} {last}'.strip()]
        parts = [names] if is_team or len(names) == 1 else [[name] for name in names]
        for i, people in enumerate(parts):
            if disc == 'OL' and format_name == 'Tag-OL':
                source_id = f'sportjahrbuch-{year}:tag-ol:{category.replace(" ", "_")}'
            else:
                source_id = f'excel-{year}:{entry["sheet"]}:row-{entry["row"]}' + (f':tie-{i+1}' if len(parts)>1 else '')
            if source_id in seen:
                raise ValueError(f'Duplicate workbook award ID: {source_id}')
            seen.add(source_id)
            path = HISTORIC_XLSX_DIR / entry['source_file']
            snapshot = str(path.relative_to(ROOT))
            original['awards'].append({'id':source_id, 'year':year, 'discipline':disc,
                'format':format_name, 'category':category, 'title_type':'ÖSTM' if ski_sprint_state else 'ÖM',
                'title_text':entry['title'], 'gender':'female' if category.startswith('D') else 'male',
                'club':entry['club'].strip() or None,
                'members':[{'name':name, 'source_row':source_id} for name in people],
                'source_rows':[source_id], 'notes':['user_supplied_workbook_2001_2002'] + (['source_title_corrected_senior_class_yearbook'] if senior_night else []) + (['source_title_corrected_ski_sprint_user_yearbook'] if ski_sprint_state else []),
                'printed_names':', '.join(people), 'source_snapshot':snapshot})
            original['source_rows'].append({'id':source_id, 'year':year,
                'cells':[{'text':entry[k]} for k in ('discipline','title','format','category','first_or_team','last','club','extra_1','extra_2')],
                'kind':'award', 'award_id':source_id, 'source_snapshot':snapshot,
                'original_sheet':entry['sheet'], 'original_row':int(entry['row'])})
    # 2001 D-12 is absent in Excel but explicitly named in the yearbook.
    extra_id = 'sportjahrbuch-2001:tag-ol:D_-12'
    if extra_id not in seen:
        snapshot = str((SPORTJAHRBUCH_DIR / 'sportjahrbuch-2001-orientierung.pdf').relative_to(ROOT))
        original['awards'].append({'id':extra_id,'year':2001,'discipline':'OL','format':'Tag-OL',
            'category':'D -12','title_type':'ÖM','title_text':'Österreichische Meister',
            'gender':'female','club':'ASKÖ Henndorf','members':[{'name':'Elisa Elstner','source_row':extra_id}],
            'source_rows':[extra_id],'notes':['sportjahrbuch_visual_transcription','club_crosschecked_other_meistertafel_years'],
            'printed_names':'Elisa Elstner','source_snapshot':snapshot})
        original['source_rows'].append({'id':extra_id,'year':2001,'cells':[{'text':'D -12'},{'text':'Elisa Elstner'},{'text':'S'}],
            'kind':'award','award_id':extra_id,'source_snapshot':snapshot})
    return original


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--check',action='store_true'); args=parser.parse_args()
    data=combined_data()
    text=json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n'
    if args.check:
        if not OUT.is_file() or OUT.read_text()!=text: raise SystemExit('Structured source differs')
    else:
        OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(text)
    print(f"{len(data['awards'])} source awards, {sum(len(x['members']) for x in data['awards'])} names, "
          f"{sum(x['kind']=='unclassified' for x in data['source_rows'])} unclassified source rows")


if __name__=='__main__': main()
