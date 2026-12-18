import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'ingest'))
import structure_oefol_meistertafel as source
import audit_oefol_name_evidence as name_audit
import build_oefol_name_display as name_display


class MeistertafelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = source.structure(source.SNAPSHOT.read_bytes())
        cls.by_id = {a['id']:a for a in cls.data['awards']}

    def test_name_audit_handles_name_order_and_pairs(self):
        self.assertIn('anna sophie mayr', name_audit.result_names('Foidl Elena + Mayr Anna Sophie'))
        self.assertIn('irene greiner loschnigg', name_audit.result_names('Greiner-Löschnigg Irene'))
        self.assertNotIn('loschnigg greiner irene', name_audit.result_names('Greiner-Löschnigg Irene'))

    def test_name_display_rejects_duplicate_confirmations(self):
        awards = [{'members': [{'source_row': 'r1', 'name': 'Original'}]}]
        c = {'source_row': 'r1', 'source_name': 'Original', 'first_name': 'A', 'last_name': 'B', 'oefol_id': None}
        with self.assertRaisesRegex(ValueError, 'Doppelte Personenbestätigung'):
            name_display.build(awards, [], [c, c])

    def test_every_nonempty_source_row_is_accounted_for(self):
        rows = self.data['source_rows']
        self.assertEqual(len(rows), 7964)
        self.assertEqual(len({r['id'] for r in rows}), len(rows))
        self.assertFalse([r for r in rows if r['kind'] == 'unclassified'])
        self.assertEqual({r['year'] for r in rows}, set(range(1966,2026)))
        self.assertTrue(all(a['title_type'] in ('ÖM','ÖSTM') for a in self.data['awards']))
        self.assertTrue(all(a['members'] for a in self.data['awards']))

    def test_incremental_2026_preserves_history_and_formats(self):
        combined = source.combined_data()
        new = [a for a in combined['awards'] if a['year'] == 2026]
        self.assertEqual(len(new), 259)
        additions = ('tablepress-supplement-', 'sportjahrbuch-', 'excel-')
        self.assertEqual([a for a in combined['awards'] if a['year'] != 2026 and not a['id'].startswith(additions)], self.data['awards'])
        self.assertEqual([r for r in combined['source_rows'] if r['year'] != 2026 and not r['id'].startswith(additions)], self.data['source_rows'])
        self.assertFalse([r for r in combined['source_rows'] if r['kind'] == 'unclassified'])
        by_id = {a['id']:a for a in new}
        self.assertEqual((by_id['tablepress-80:row-213']['discipline'], by_id['tablepress-80:row-213']['format']), ('MTBO', 'Massenstart'))
        self.assertEqual((by_id['tablepress-80:row-283']['discipline'], by_id['tablepress-80:row-283']['format']), ('Ski-O', 'Verfolgung'))
        self.assertEqual(len(by_id['tablepress-80:row-102']['members']), 3)
        self.assertEqual(by_id['tablepress-80:row-3']['members'][0]['display_name'], 'Jasmina GASSNER')
        self.assertEqual(by_id['tablepress-80:row-261']['club'], 'Orienteering Imst Oberland')
        self.assertIn('source_note:nicht in der Ergebnisliste', by_id['tablepress-80:row-261']['notes'])

    def test_historical_workbook_tag_ol_is_deduplicated(self):
        data = source.combined_data()
        extra = [a for a in data['awards'] if a['id'].startswith('sportjahrbuch-')]
        self.assertEqual({y: sum(a['year'] == y for a in extra) for y in (2001, 2002)}, {2001: 21, 2002: 22})
        self.assertTrue(all((a['format'], a['title_type']) == ('Tag-OL', 'ÖM') for a in extra))
        self.assertEqual(len({a['id'] for a in extra}), len(extra))
        self.assertEqual(next(a for a in extra if a['id'] == 'sportjahrbuch-2002:tag-ol:H_60-')['club'], 'NF Wien')
        self.assertEqual(next(a for a in extra if a['id'] == 'sportjahrbuch-2002:tag-ol:D_15-16')['members'][0]['name'], 'Michaela Zechner')
        self.assertEqual(next(a for a in extra if a['id'] == 'sportjahrbuch-2002:tag-ol:D_13-14')['club'], 'HSV Absam')

    def test_historical_workbook_teams_ties_and_staatsmeister(self):
        awards = source.combined_data()['awards']
        by_id = {a['id']: a for a in awards}
        team = by_id['excel-2001:Tabelle1:row-235']
        self.assertEqual(team['title_type'], 'ÖM')
        self.assertEqual(len(team['members']), 3)
        self.assertEqual(team['club'], 'TV Fürstenfeld')
        tied = [a for a in awards if a['id'].startswith('excel-2001:Tabelle1:row-218:tie-')]
        self.assertEqual({a['members'][0]['name'] for a in tied}, {'Manuela Cerwenka', 'Stephanie Kellner'})
        self.assertTrue(all(len(a['members']) == 1 for a in tied))
        for row in (25, 36, 133):
            self.assertNotIn(f'excel-2002:Tabelle1:row-{row}', by_id)
        self.assertEqual(by_id['sportjahrbuch-2001:tag-ol:H_17-18']['members'][0]['name'], 'Florian Arthofer')
        for year, row in ((2001,225), (2002,87)):
            senior = by_id[f'excel-{year}:Tabelle1:row-{row}']
            self.assertEqual((senior['category'], senior['title_type']), ('H 45-', 'ÖM'))
            self.assertIn('source_title_corrected_senior_class_yearbook', senior['notes'])
        for row, name in ((265, 'Regina Habenicht'), (270, 'Markus Buchtele')):
            champion = by_id[f'excel-2001:Tabelle1:row-{row}']
            self.assertEqual((champion['title_type'], champion['members'][0]['name']), ('ÖSTM', name))
            self.assertIn('source_title_corrected_ski_sprint_user_yearbook', champion['notes'])
        self.assertEqual(len(by_id), len(awards))

    def test_2019_supplements_preserve_tied_titles_without_duplicates(self):
        awards = source.combined_data()['awards']
        extra = [a for a in awards if a['id'].startswith('tablepress-supplement-')]
        self.assertEqual(len([a for a in extra if a['discipline'] == 'MTBO']), 40)
        self.assertEqual(len([a for a in extra if a['discipline'] == 'Ski-O']), 36)
        tied = [a for a in extra if a['format'] == 'MTBO Sprint' and a['title_type'] == 'ÖSTM' and a['gender'] == 'female']
        self.assertEqual({a['members'][0]['name'] for a in tied}, {'Marina REINER', 'Sonja ZINKL'})
        self.assertEqual({a['club'] for a in tied}, {'NF Villach Orienteering', 'LZ Omaha'})
        self.assertEqual(len({a['id'] for a in awards}), len(awards))

    def test_2019_ol_csv_matches_existing_titles_and_team_members(self):
        filename = '16-OL-Meistertafel-2019-2022-12-13.csv'
        extra = source.imported_csv_2019(filename, (source.SUPPLEMENT_DIR / filename).read_bytes())['awards']
        old = [a for a in self.data['awards'] if a['year'] == 2019 and a['discipline'] == 'OL']
        def signature(a):
            return (a['format'], a['title_type'], (a['category'] or '').strip(),
                    tuple(sorted(m['name'].casefold() for m in a['members'])), a['club'])
        self.assertEqual(sorted(map(signature, extra)), sorted(map(signature, old)))

    def test_2014_malformed_rowspan_does_not_eat_next_title(self):
        a = self.by_id['tablepress-18:row-149']
        self.assertEqual((a['discipline'],a['format'],a['category'],a['title_type'],a['club']),
                         ('OL','Mannschaft','bis 18','ÖM','NF Wien'))
        self.assertEqual([m['name'] for m in a['members']], ['Florian KURZ','Dominik JANDL','Clemens WOLFRAM'])

    def test_confirmed_1977_1987_and_1991_1998_title_types(self):
        relay = self.by_id['tablepress-55:row-32']
        self.assertEqual((relay['year'], relay['gender'], relay['category'], relay['source_title_type'], relay['title_type']),
                         (1977, 'female', 'ab 17', 'ÖM', 'ÖSTM'))
        self.assertEqual(self.by_id['tablepress-54:row-35']['title_type'], 'ÖSTM')
        for n in (19,20,21,22):
            a = self.by_id[f'tablepress-45:row-{n}']
            self.assertEqual((a['year'], a['format'], a['source_title_type'], a['title_type']), (1987,'OL','ÖSTM','ÖM'))
        for y in range(1991,1999):
            rows = [a for a in self.data['awards'] if a['year']==y and a['format']=='Nacht-OL' and a['category']=='H 45']
            self.assertEqual(len(rows), 1)
            self.assertEqual((rows[0]['source_title_type'], rows[0]['title_type']), ('ÖSTM','ÖM'))

    def test_2022_skio_sprint_walther_category_preserves_source(self):
        a = self.by_id['tablepress-7:row-194']
        self.assertEqual((a['category'], a['gender']), ('ab 35', 'female'))
        self.assertEqual((a['source_category'], a['source_gender']), ('bis 35', 'male'))
        self.assertIn('event_3615', a['category_evidence_url'])

    def test_2026_skio_mixed_45_user_assessment_preserves_source(self):
        combined = {a['id']: a for a in source.combined_data()['awards']}
        for row in ('tablepress-80:row-279', 'tablepress-80:row-280'):
            a = combined[row]
            self.assertEqual((a['title_type'], a['source_title_type']), ('ÖM', 'ÖSTM'))
            self.assertIn('title_type_corrected_user_assessment_2026-11-27', a['notes'])
        for row in ('tablepress-80:row-277', 'tablepress-80:row-278'):
            a = combined[row]
            self.assertEqual((a['title_type'], a['source_title_type']), ('ÖM', 'ÖSTM'))
            self.assertIn('title_type_corrected_later_source_screenshot', a['notes'])

    def test_alexander_xander_berger_no_unverified_blanket_merge(self):
        overlay = json.loads((ROOT / 'site/oefol/person-display.json').read_text())
        rows = {c['source_row'] for c in overlay['confirmations'] if c['oefol_id'] == 2439}
        self.assertFalse({'tablepress-26:row-99', 'tablepress-26:row-57'} & rows)

    def test_teammates_ties_and_historical_tabular_rows(self):
        a = self.by_id['tablepress-70:row-103']
        self.assertEqual((a['year'],a['format'],a['title_type'],a['gender']), (2025,'Staffel','ÖSTM','female'))
        self.assertEqual([m['name'] for m in a['members']], ['Lina Buchberger','Tina Tiefenböck','Jasmina Gassner'])
        a = self.by_id['tablepress-19:row-11']
        self.assertEqual([m['name'] for m in a['members']], ['Denise HLOSTA','Martina WALCH'])
        self.assertEqual(a['members'][1]['club'], 'SU Schöckl Orienteering')
        a = self.by_id['tablepress-34:row-80']
        self.assertEqual(len(a['members']),3)
        self.assertEqual((a['title_type'],a['category'],a['club']),('ÖSTM','D 19','TVN Wien'))

    def test_team_names_in_single_cells_are_separated_without_guessing(self):
        self.assertEqual(source.member_names('Christine Calvet / Barbara Kastner / Marina Skern', 'Mannschaft'),
                         ['Christine Calvet', 'Barbara Kastner', 'Marina Skern'])
        self.assertEqual(source.member_names('Barbara Kastner Claudia Bonek Marina Skern', 'Mannschaft'),
                         ['Barbara Kastner', 'Claudia Bonek', 'Marina Skern'])
        self.assertEqual(source.member_names('Helena AUS DER SCHMITTEN', 'Staffel'), ['Helena AUS DER SCHMITTEN'])
        self.assertEqual(source.member_names('Rose Marie Reindl', 'Staffel'), ['Rose Marie Reindl'])
        self.assertEqual(source.member_names('Michael Tobler. Michael Stockmayer, Manfred Stockmayer', 'Ski-O Staffel'),
                         ['Michael Tobler', 'Michael Stockmayer', 'Manfred Stockmayer'])
        a = self.by_id['tablepress-10:row-106']
        self.assertEqual([m['name'] for m in a['members']], ['Bernd Bäuchler', 'Pierre Kaltenbacher', 'Markus Plohn'])
        self.assertEqual(a['club'], 'HSV OL Wr. Neustadt')
        self.assertEqual(a['printed_names'], 'Bernd Bäuchler, Pierre Kaltenbacher Markus Plohn HSV')
        a = self.by_id['tablepress-7:row-131']
        self.assertEqual([m['name'] for m in a['members']], ['Lilli Egger', 'Romy Anker'])
        self.assertEqual(a['club'], 'Orienteering Innsbruck Imst')
        self.assertIn('club_repeated_in_name_cell', a['notes'])

    def test_no_other_team_member_has_four_or_more_name_parts(self):
        long_names = [(a['id'], m['name']) for a in self.data['awards'] if source.team_format(a['format'])
                      for m in a['members'] if len(m['name'].split()) >= 4]
        self.assertEqual(long_names, [('tablepress-12:row-140', 'Helena AUS DER SCHMITTEN')])

    def test_missing_and_disputed_values_are_not_invented(self):
        a = self.by_id['tablepress-34:row-2']
        self.assertIsNone(a['club'])
        self.assertIn('name_or_club_ambiguous',a['notes'])
        self.assertFalse(any('nicht ausgetragen' in m['name'].lower() for a in self.data['awards'] for m in a['members']))
        self.assertTrue(any(any(note.startswith('section_year_conflict:') for note in a['notes']) for a in self.data['awards']))

    def test_older_state_champion_names_are_not_categories(self):
        for row, name in [('tablepress-29:row-120', 'Elisabeth Hohenwarter'),
                          ('tablepress-26:row-182', 'Michaela GIGON'),
                          ('tablepress-32:row-77', 'Andreas Pölzl')]:
            award = self.by_id[row]
            self.assertIsNone(award['category'])
            self.assertEqual(award['members'][0]['name'], name)
        self.assertFalse([a for a in self.data['awards'] if a['category'] in
                          ('Elisabeth','Michaela','Christian','Sonja','Johann','Thomas','Agota','Andreas')])

    def test_generated_data_is_reproducible(self):
        expected=json.dumps(source.combined_data(),ensure_ascii=False,separators=(',',':'))+'\n'
        self.assertEqual(source.OUT.read_text(),expected)

    def test_1977_staffel_title_user_confirmed_with_source_provenance(self):
        a = self.by_id['tablepress-55:row-33']
        self.assertEqual((a['title_type'], a['source_title_type']), ('ÖSTM', 'ÖM'))
        self.assertEqual([m['name'] for m in a['members']], ['Ernst Bonek', 'Roland Arbter', 'Helmut Grassinger'])
        self.assertIn('title_type_corrected_user_confirmation_2026-11-27', a['notes'])

    def test_name_corrections_keep_source_rows_and_are_published_in_overlay(self):
        corrections = json.loads((ROOT / 'data/review/oefol_meistertafel_name_corrections.json').read_text())['corrections']
        combined = source.combined_data()
        members = {(m['source_row'],m['name']) for a in combined['awards'] for m in a['members']}
        self.assertTrue(all((c['source_row'],c['source_name']) in members for c in corrections))
        self.assertEqual(corrections, json.loads((ROOT / 'site/oefol/person-display.json').read_text())['corrections'])
        by_key = {(c['source_row'], c['source_name']): c for c in corrections}
        self.assertEqual(by_key[('tablepress-23:row-79', 'Jandl DOMINIK')]['first_name'], 'Dominik')
        self.assertEqual(by_key[('tablepress-38:row-84', 'Julia Dal Bianko')]['last_name'], 'Dal-Bianco')
        self.assertEqual(sum(c['source_name'] == 'Claudia Künzl' for c in corrections), 9)

    def test_official_clubs_use_shared_registry(self):
        clubs = {c['code']: c['name'] for c in self.data['official_clubs']}
        self.assertEqual(clubs['GO_'], 'GO_Harzberg/Bad_Voeslau')
        self.assertEqual(clubs['HSVOLWN'], 'HSV OL Wiener Neustadt')

    def test_confirmed_tiefenboeck_rows_keep_source_names(self):
        overlay=json.loads((ROOT / 'site/oefol/person-display.json').read_text())
        confirmed={c['source_row']:c for c in overlay['confirmations']}
        self.assertEqual(confirmed['tablepress-17:row-142']['oefol_id'],3165)
        self.assertEqual(confirmed['tablepress-17:row-148']['oefol_id'],2710)
        self.assertEqual(self.by_id['tablepress-17:row-140']['members'][2]['name'],'TIEFENBÖCK')
        self.assertEqual(self.by_id['tablepress-17:row-146']['members'][2]['name'],'TIEFENBÖCK')

    def test_multiple_resolutions_from_same_source_row(self):
        overlay=json.loads((ROOT / 'site/oefol/person-display.json').read_text())
        confirmed={(c['source_row'],c['source_name']):c for c in overlay['confirmations']}
        self.assertEqual(confirmed[('tablepress-37:row-83','F.Kölbl')]['oefol_id'],890)
        self.assertEqual(confirmed[('tablepress-37:row-83','P.Hartinger')]['oefol_id'],870)
        self.assertEqual(confirmed[('tablepress-9:row-154','David')]['oefol_id'],8792)

    def test_reinisch_2010_relay_and_2006_club_keep_provenance(self):
        overlay = json.loads((ROOT / 'site/oefol/person-display.json').read_text())
        confirmed = {(c['source_row'], c['source_name']): c for c in overlay['confirmations']}
        c = confirmed[('tablepress-22:row-107', 'Theresia REINISCH')]
        self.assertEqual((c['first_name'], c['oefol_id']), ('Theresa', 2354))
        self.assertIn('Magazin2010-04', c['source_url'])
        a = self.by_id['tablepress-26:row-186']
        self.assertEqual((a['source_club'], a['club']), ('NF V,', 'NF Villach'))
        self.assertEqual(a['members'][0]['name'], 'Helena Reinisch')

    def test_hauser_2024_sprint_club_is_sourced(self):
        a = self.by_id['tablepress-9:row-232']
        self.assertEqual((a['year'], a['format'], a['members'][0]['name']), (2024, 'Sprint', 'Maria Hauser'))
        self.assertIsNone(a['source_club'])
        self.assertEqual(a['club'], 'Naturfreunde Kitzbühel')
        self.assertIn('club_from_corroborating_source', a['notes'])
        self.assertIn('kitzbuehel.naturfreunde.at', a['club_evidence_url'])

    def test_stockmayer_typo_keeps_original_and_uses_confirmed_id(self):
        a = self.by_id['tablepress-8:row-176']
        self.assertEqual(a['members'][0]['name'], 'Micheal Stockmayer')
        overlay = json.loads((ROOT / 'site/oefol/person-display.json').read_text())
        c = next(c for c in overlay['confirmations'] if c['source_row'] == a['id'])
        self.assertEqual((c['first_name'], c['last_name'], c['oefol_id']), ('Michael', 'Stockmayer', 816))

    def test_runner_typo_corrections_preserve_source_and_canonical_identity(self):
        overlay = json.loads((ROOT / 'site/oefol/person-display.json').read_text())
        confirmed = {(c['source_row'], c['source_name']): c for c in overlay['confirmations']}
        for row, original, first, last, person_id in [
            ('tablepress-8:row-103', 'Mathias Gröll', 'Matthias', 'Gröll', 3692),
            ('tablepress-7:row-101', 'Mathias Gröll', 'Matthias', 'Gröll', 3692),
            ('tablepress-70:row-13', 'Anna Simsch', 'Annika', 'Simsch', 10356),
            ('tablepress-14:row-122', 'Martina SKERN', 'Marina', 'Skern', 2134),
        ]:
            award = next(a for a in self.data['awards'] if any(m['source_row'] == row and m['name'] == original for m in a['members']))
            self.assertTrue(any(m['source_row'] == row and m['name'] == original for m in award['members']))
            c = confirmed[(row, original)]
            self.assertEqual((c['first_name'], c['last_name'], c['oefol_id']), (first, last, person_id))

    def test_additional_name_review_preserves_source_and_team_members(self):
        overlay = json.loads((ROOT / 'site/oefol/person-display.json').read_text())
        confirmed = {(c['source_row'], c['source_name']): c for c in overlay['confirmations']}
        all_awards = source.combined_data()['awards']
        for row, original, expected, person_id in [
            ('tablepress-9:row-105', 'Felix Borsitzy', 'Felix Borsitzky', 8557),
            ('tablepress-11:row-69', 'Camilla AIGMÃœLLER', 'Camilla Aigmüller', 8582),
            ('tablepress-8:row-18', 'Iryna Tamavska', 'Iryna Tarnavska', None),
            ('tablepress-20:row-116', 'Susi BEITSBERGER', 'Susi Veitsberger', 1204),
            ('tablepress-38:row-89', 'Tobias Breitschädl', 'Tobias Breitschädel', 2915),
            ('tablepress-38:row-89', 'Felix Breitschädl', 'Felix Breitschädel', 15),
            ('tablepress-10:row-128', 'Zigm. Vente', 'Vente Zigmantaite', 9007),
            ('tablepress-9:row-39', 'Gloria Kerschbaum', 'Gloria Kerschbaum', None),
            ('tablepress-7:row-105', 'Nikolas Hinterplattner', 'Nikolaus Hinterplattner', 8899),
            ('tablepress-7:row-228', 'Maria Varga', 'Marie Varga', 8332),
            ('tablepress-18:row-143', 'Wiliam FENK', 'William Fenk', 7161),
            ('tablepress-47:row-49', 'Reiterer', 'Wolfgang Reiterer', 4081),
            ('tablepress-24:row-200', 'Tina Wilfing', 'Tina Wilfinger', 2591),
            ('tablepress-10:row-160', 'Katja Walther', 'Katja Walther', None),
            ('tablepress-7:row-194', 'Katja Walther', 'Katja Walther', None),
            ('tablepress-7:row-211', 'Katja Walther', 'Katja Walther', None),
            ('tablepress-7:row-231', 'Katja Walther', 'Katja Walther', None),
            ('tablepress-9:row-255', 'Katja Walther', 'Katja Walther', None),
            ('tablepress-9:row-189', 'Katja Walther', 'Katja Walther', None),
            ('tablepress-17:row-8', 'Jürgen DEUBEL', 'Joergen Deubel', 6452),
            ('tablepress-17:row-181', 'Jürgen DEUBEL', 'Joergen Deubel', 6452),
            ('tablepress-15:row-173', 'Felix RUTHER', 'Felix Ruthner', None),
            ('tablepress-15:row-185', 'Mathias REINER', 'Matthias Reiner', 3143),
            ('tablepress-8:row-131', 'Irene Greiner-Löschnigg', 'Irene Greiner-Löschnigg', 9013),
            ('tablepress-13:row-7', 'Marie Philine BISPING', 'Marie Philine Bisping', 8476),
            ('tablepress-10:row-130', 'Anna Sophie Mayr', 'Anna Sophie Mayr', 9635),
            ('tablepress-10:row-130', 'Elena Foidl', 'Elena Foidl', 8610),
            ('tablepress-80:row-279', 'Katja Walter', 'Katja Walther', None),
            ('tablepress-17:row-116', 'Simon WIESING', 'Simon Wiesinger', 2985),
            ('tablepress-14:row-89', 'Martha POMMER', 'Martha Prommer', 2714),
            ('tablepress-19:row-247', 'Waldtraud RITTER', 'Waltraud Ritter', 3850),
            ('tablepress-19:row-136', 'Georg GITTMAIER', 'Georg Gittmaier', 528),
            ('tablepress-19:row-295', 'Paul PACHER', 'Paul Pacher', 2518),
            ('tablepress-19:row-296', 'Tobias KUGLER', 'Tobias Kugler', 3103),
        ]:
            self.assertTrue(any(m['source_row'] == row and m['name'] == original for a in all_awards for m in a['members']))
            c = confirmed[(row, original)]
            self.assertEqual((c['first_name'] + ' ' + c['last_name'], c['oefol_id']), (expected, person_id))

    def test_mannschaft_2010_manfred_stockmayer_preserves_original(self):
        a = self.by_id['tablepress-22:row-154']
        self.assertEqual(a['members'][1]['name'], 'Martin STOCKMAYER')
        self.assertEqual(a['members'][2]['name'], 'Michael STOCKMAYER')
        overlay = json.loads((ROOT / 'site/oefol/person-display.json').read_text())
        c = next(c for c in overlay['confirmations'] if c['source_row'] == 'tablepress-22:row-155')
        self.assertEqual((c['source_name'], c['first_name'], c['last_name'], c['oefol_id']),
                         ('Martin STOCKMAYER', 'Manfred', 'Stockmayer', None))
        self.assertIn('magazin2010-04', c['source_url'])

    def test_arbter_vera_reverse_name_preserves_original(self):
        a = self.by_id['tablepress-9:row-91']
        self.assertEqual(a['members'][0]['name'], 'Arbter Vera')
        overlay = json.loads((ROOT / 'site/oefol/person-display.json').read_text())
        c = next(c for c in overlay['confirmations'] if c['source_row'] == a['id'])
        self.assertEqual((c['source_name'], c['first_name'], c['last_name']), ('Arbter Vera', 'Vera', 'Arbter'))

    def test_2001_hejjas_is_fruzsi_with_original_preserved(self):
        a = self.by_id['tablepress-31:row-9']
        self.assertEqual(a['members'][0]['name'], 'Agata HEJJAS')
        overlay = json.loads((ROOT / 'site/oefol/person-display.json').read_text())
        c = next(c for c in overlay['confirmations'] if c['source_row'] == a['id'])
        self.assertEqual((c['first_name'], c['last_name']), ('Fruzsi', 'Hejjas'))

    def test_gigon_and_tobler_source_corrections_preserve_provenance(self):
        overlay = json.loads((ROOT / 'site/oefol/person-display.json').read_text())
        confirmed = {(c['source_row'], c['source_name']): c for c in overlay['confirmations']}
        gigon = confirmed[('tablepress-34:row-2', 'Michaela Gigon OLT Transdanubien')]
        self.assertEqual((gigon['first_name'], gigon['last_name'], gigon['club']), ('Michaela', 'Gigon', 'OLT Transdanubien'))
        for row in ('tablepress-43:row-11', 'tablepress-44:row-55', 'tablepress-45:row-8', 'tablepress-45:row-37', 'tablepress-45:row-65', 'tablepress-47:row-6', 'tablepress-47:row-24', 'tablepress-48:row-47'):
            self.assertEqual(confirmed[(row, 'Barbara Tobler')]['oefol_id'], 822)

    def test_hlost_name_typo_preserves_source(self):
        overlay = json.loads((ROOT / 'site/oefol/person-display.json').read_text())
        confirmed = {(c['source_row'], c['source_name']): c for c in overlay['confirmations']}
        for row in ('tablepress-24:row-91', 'tablepress-25:row-67'):
            self.assertEqual(self.by_id[row]['members'][0]['name'], 'Manuela Hlost')
            c = confirmed[(row, 'Manuela Hlost')]
            self.assertEqual((c['first_name'], c['last_name']), ('Manuela', 'Hlosta'))

    def test_anika_gassner_source_variants(self):
        overlay = json.loads((ROOT / 'site/oefol/person-display.json').read_text())
        confirmed = {(c['source_row'], c['source_name']): c for c in overlay['confirmations']}
        for row, original in [('tablepress-8:row-102','Anita Gassner'), ('tablepress-7:row-100','Anita Gassner'), ('tablepress-25:row-82','Anita Gassner'), ('tablepress-24:row-15','Annika Gassner'), ('tablepress-26:row-84','Annika Gassner')]:
            self.assertTrue(any(m['name'] == original for m in self.by_id[row]['members']))
            self.assertEqual(confirmed[(row, original)]['first_name'], 'Anika')

    def test_season_person_crosscheck_is_scoped_to_specific_source(self):
        a = self.by_id['tablepress-15:row-278']
        self.assertEqual((a['source_club'], a['club'], a['members'][0]['name']),
                         ('Kitzbühel', 'NF Kitzbühel', 'Lisa KRIMBACHER'))
        a = self.by_id['tablepress-26:row-80']
        self.assertEqual((a['source_club'], a['club'], a['members'][0]['name']),
                         ('NF Villach', 'NF Wien', 'Vera Arbter'))

    def test_ex_aequo_second_team_keeps_own_club(self):
        a = self.by_id['tablepress-8:row-106']
        members = {m['name']:m.get('club') or a['club'] for m in a['members']}
        self.assertEqual(members['Matilda Buschek'], 'Naturfreunde Wien')
        self.assertEqual(members['Emma Frey'], 'OL Kufstein')
        self.assertEqual(members['Maya Eichmüller'], 'OL Kufstein')

    def test_official_2015_team_rosters_cover_all_source_rows(self):
        overlay=json.loads((ROOT / 'site/oefol/person-display.json').read_text())
        byrow={c['source_row']:c for c in overlay['confirmations']}
        for row in range(140,173):
            self.assertIn(f'tablepress-17:row-{row}', byrow)
        self.assertEqual(byrow['tablepress-17:row-140']['first_name'],'Maya')
        self.assertEqual(byrow['tablepress-17:row-141']['first_name'],'Magdalena')
        self.assertEqual({byrow[f'tablepress-17:row-{i}']['first_name'] for i in (149,151)}, {'Jannis','Erik'})
        self.assertEqual({byrow[f'tablepress-17:row-{i}']['first_name'] for i in (152,153)}, {'Anja','Vera'})


if __name__ == '__main__': unittest.main()
