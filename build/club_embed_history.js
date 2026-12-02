"use strict";
// Reuse the two independently prepared title datasets, not club aggregates.
module.exports = function clubEmbedHistory(history, meistertafel, wolv) {
  const clubKey = value => String(value || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]/g, '');
  const aliases = new Set(['nfwien', 'naturfreundewien', 'natufreundewien', 'tvnwien']);
  const disciplines = {footOrienteering:'OL', skiOrienteering:'Ski-O', mountainbikeOrienteering:'MTBO', trailOrienteering:'Trail-O'};
  const clubAward = a => a.members.some(m => aliases.has(clubKey(m.club || a.club)));
  const earliest = Math.min(...meistertafel.awards.filter(clubAward).map(a => a.year),
    ...wolv.awards.filter(a => a.source === 'WOLV' && aliases.has(clubKey(a.club))).map(a => a.year));
  if (!Number.isInteger(earliest) || earliest >= 2013) throw new Error('Kein historischer Meistertitel gefunden');
  const years = Object.fromEntries(Array.from({length: 2013-earliest}, (_, i) => [String(earliest+i), {}]));
  for (const [year, value] of Object.entries(years)) {
    if (!meistertafel.awards.some(a => a.year === +year) || (+year >= 1972 && !wolv.awards.some(a => a.year === +year && a.source === 'WOLV')))
      throw new Error(`Historische Meistertafel für ${year} fehlt`);
    const awards = meistertafel.awards.filter(a => a.year === +year && clubAward(a));
    // Each award is a single competition/category title; this also keeps
    // team and night-pair titles to one medal rather than one per athlete.
    value.national = new Set(awards.map(a => a.id)).size;
    const unknown=awards.filter(a=>!Object.values(disciplines).includes(a.discipline));
    if (unknown.length) throw new Error(`Unbekannte ÖFOL-Disziplin in ${year}: ${unknown[0].discipline}`);
    value.national_by_sport = Object.fromEntries(Object.entries(disciplines).map(([key, discipline]) => [key,
      meistertafel.awards.some(a=>a.year===+year && a.discipline===discipline)
        ? new Set(awards.filter(a=>a.discipline===discipline).map(a=>a.id)).size : null]));
    value.national_source = 'oefol';
    value.national_incomplete = +year === 2001 || +year === 2002;
    const vienna = wolv.awards.filter(a => a.year === +year && a.source === 'WOLV' && aliases.has(clubKey(a.club)));
    value.vienna = +year < 1972 ? null : new Set(vienna.map(a => a.id)).size;
    value.vienna_source = 'wolv';
    value.vienna_incomplete = +year >= 1972 && +year < 1994;
  }
  return {...history, years, national_source_url: meistertafel.source_url, national_source_snapshot: meistertafel.source_snapshot,
    vienna_source: 'WOLV-Meistertafel'};
};
