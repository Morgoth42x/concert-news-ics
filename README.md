# concert-news → iCal

[English version](README.en.md)

Exportiert den [Konzertkalender von concert-news.de](https://www.concert-news.de/konzertkalender/) (Hamburg) als `.ics`-Datei. Die Seite bietet weder API noch iCal-Export, deshalb liest das Skript die HTML-Liste aus (`TT.MM.JJJJ – Künstler [– Tour] – Location`).

Nur Python-Standardbibliothek, keine Abhängigkeiten.

## Verwendung

```sh
./concert_news_ics.py -o konzerte.ics                 # alle kommenden Konzerte
./concert_news_ics.py -v knust -v logo -o klein.ics   # nur bestimmte Locations
./concert_news_ics.py -a 'heilung|dead south' -o meine.ics
./concert_news_ics.py --all -o alles.ics              # inkl. vergangener Termine
```

| Option | Bedeutung |
|---|---|
| `-o, --output` | Ausgabedatei (Standard: stdout) |
| `-a, --artist` | Regex-Filter auf Künstler/Titel, mehrfach möglich (ODER) |
| `-v, --venue` | Regex-Filter auf Location, mehrfach möglich (ODER) |
| `--all` | Auch vergangene Termine aufnehmen |
| `--name` | Kalendername |
| `--no-dedupe` | Doppelte Einträge nicht zusammenführen |
| `--show-dupes` | Zusammengeführte Doppelungen anzeigen (stderr) |
| `--input` | Lokale HTML-Datei statt Abruf |

## Termine

- Ganztagstermine (die Seite nennt keine Uhrzeiten), als „frei“ markiert
- Doppelte Einträge werden zusammengeführt: gleicher Tag und gleiche Location, dazu ein praktisch gleicher Titel (Groß-/Kleinschreibung, Apostrophe, Tour-Zusatz, kleine Tippfehler). Behalten wird der ausführlichste Titel.
- `LOCATION`: „Location, Hamburg“
- Von concert-news.de präsentierte Konzerte haben die Beschreibung „concert-news.de präsentiert“
- Die UID wird aus Datum, Location und Künstlername gebildet (ohne Tour-Zusatz, Groß-/Kleinschreibung und Satzzeichen). Ändert die Seite nur den Tour-Zusatz oder die Schreibweise, bleibt die UID gleich. Neue UIDs gibt es erst, wenn sich Datum, Location oder der Künstlername selbst ändern (z. B. Tippfehler-Korrektur).
- Jeder Lauf schreibt die Datei komplett neu als Abbild der aktuellen Seite. Neue Termine kommen dazu, entfernte und vergangene fallen raus.
- Beim **Abo** spiegelt der Kalender immer die aktuelle Datei. Beim **Import** werden Termine nur hinzugefügt und nie gelöscht; ein erneuter Import kann je nach App Dubletten erzeugen. Daher besser abonnieren oder vor einem neuen Import den alten Kalender löschen.

## Als Abo nutzen

Der Kalender wird per GitHub Actions alle 6 Stunden neu erzeugt und über GitHub Pages veröffentlicht:

- Abo-URL: `https://morgoth42x.github.io/concert-news-ics/konzerte.ics`
- Startseite mit Abo-Button: https://morgoth42x.github.io/concert-news-ics/

**Abonnieren:**
- **Mac (Kalender.app):** Ablage → Neues Kalenderabonnement → URL eintragen. Als Ort „iCloud“ wählen, dann erscheint der Kalender auch auf dem iPhone.
- **iPhone:** Einstellungen → Apps → Kalender → Accounts → Account hinzufügen → Andere → Kalenderabo hinzufügen.
- **Google Kalender:** Weitere Kalender → „+“ → Per URL.

Der Workflow (`.github/workflows/pages.yml`) läuft alle 6 Stunden (Minute 17, UTC), nach jedem Push und manuell über `gh workflow run pages.yml`. concert-news.de zeigt manchen GitHub-Servern eine Bot-Schutz-Seite statt des Kalenders. Das Skript versucht es dann bis zu dreimal; klappt es nicht, wird der Lauf ohne Fehler übersprungen (Warnung im Log), und die zuletzt veröffentlichte Datei bleibt online. Damit GitHub den Zeitplan nicht nach 60 Tagen Inaktivität abschaltet, aktiviert ihn der Workflow bei jedem geplanten Lauf neu.

Alternativ lokal per Cron und eigenem Webspace:

```cron
0 */12 * * * $HOME/concert-news/concert_news_ics.py -o /pfad/zum/webroot/konzerte.ics
```

Für einen einmaligen Import reicht es, die `.ics`-Datei per Doppelklick in Kalender.app zu öffnen.

## Hinweis

Ändert concert-news.de das Seitenformat, findet das Skript keine Termine mehr und bricht mit einer Fehlermeldung ab.
