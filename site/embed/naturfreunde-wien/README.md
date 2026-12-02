# Naturfreunde Wien: einbettbare Medaillenansicht

Ab 2013 verwendet die Ansicht die von OLResults berechneten ÖM-/ÖSTM- und Wiener-MS-Podestplätze. Für die Zeit davor stammen die Wiener-MS-Jahreswerte aus der WOLV-Meistertafel, die ÖM-/ÖSTM-Werte aus der ÖFOL-Meistertafel; frühere Vereinsnamen sind berücksichtigt. 2001 und 2002 enthält die ÖFOL-Quelle nur Staatsmeistertitel. Die WOLV-Quelle umfasst 1972–1993 nur die allgemeine Langdistanz, vor 1972 gab es keine offizielle Wiener Meisterschaft. Diese Beschränkungen werden angezeigt. Teammedaillen zählen einmal pro Team.

Der Pages-Workflow erzeugt `data.json` nach Datenbankvalidierung und Qualitätsprüfung mit `node build/export_club_embed.js`. Der Export verwendet dieselben Abfragen wie die Hauptansicht und vergleicht für jedes Jahr und jede Disziplin die Zählung vor und nach der Projektion. Die JSON-Datei wird nicht eingecheckt. Lokal kann sie mit demselben Befehl nach einem Datenbank-Build erzeugt werden.

Einbindung (Höhe nach Bedarf anpassen; der Inhalt ist innerhalb des Rahmens scrollbar):

```html
<iframe src="https://jhilbert.github.io/olresults2/embed/naturfreunde-wien/"
        title="Naturfreunde Wien – Meisterschaftsmedaillen"
        width="100%" height="900" loading="lazy"
        style="border:0; width:100%; max-width:100%;"></iframe>
```

Es werden keine Personen- oder Wettkampflinks in der Ansicht dargestellt. Dies ist keine Zugriffsbeschränkung auf die öffentliche OLResults-Datenbank.
