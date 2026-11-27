# concert-news → iCal

[Deutsche Version](README.md)

Exports the [concert-news.de concert calendar](https://www.concert-news.de/konzertkalender/) (Hamburg) as an `.ics` file. The site has no API or iCal export, so the script parses the HTML list (`DD.MM.YYYY – Artist [– Tour] – Venue`).

Python standard library only, no dependencies.

## Usage

```sh
./concert_news_ics.py -o konzerte.ics                 # all upcoming concerts
./concert_news_ics.py -v knust -v logo -o small.ics   # only specific venues
./concert_news_ics.py -a 'heilung|dead south' -o mine.ics
./concert_news_ics.py --all -o everything.ics         # include past events
```

| Option | Meaning |
|---|---|
| `-o, --output` | Output file (default: stdout) |
| `-a, --artist` | Regex filter on artist/title, repeatable (OR) |
| `-v, --venue` | Regex filter on venue, repeatable (OR) |
| `--all` | Include past events |
| `--name` | Calendar name |
| `--no-dedupe` | Don't merge duplicate entries |
| `--show-dupes` | Show merged duplicates (stderr) |
| `--input` | Local HTML file instead of fetching |

## Events

- All-day events (the site lists no times), marked as "free"
- Duplicate entries are merged: same day and venue plus a practically identical title (case, apostrophes, tour suffix, small typos). The most detailed title is kept.
- `LOCATION`: "Venue, Hamburg"
- Concerts presented by concert-news.de get the description "concert-news.de präsentiert"
- The UID is derived from date, venue and artist name (ignoring tour suffix, case and punctuation). If the site only changes the tour suffix or spelling, the UID stays the same. A new UID only results when date, venue or the artist name itself changes (e.g. a typo fix).
- Each run rewrites the file completely as a snapshot of the current page. New events are added, removed and past ones drop out.
- With a **subscription** the calendar always mirrors the current file. An **import** only adds events and never deletes them; re-importing may create duplicates depending on the app. So subscribe, or delete the old calendar before importing again.

## Subscribing

GitHub Actions regenerates the calendar every 6 hours and publishes it via GitHub Pages:

- Subscription URL: `https://morgoth42x.github.io/concert-news-ics/konzerte.ics`
- Landing page with subscribe button: https://morgoth42x.github.io/concert-news-ics/

**How to subscribe:**
- **Mac (Calendar.app):** File → New Calendar Subscription → enter the URL. Choose "iCloud" as location so it also shows up on the iPhone.
- **iPhone:** Settings → Apps → Calendar → Accounts → Add Account → Other → Add Subscribed Calendar.
- **Google Calendar:** Other calendars → "+" → From URL.

The workflow (`.github/workflows/pages.yml`) runs every 6 hours (minute 17, UTC), after every push, and manually via `gh workflow run pages.yml`. concert-news.de shows some GitHub servers a bot-protection page instead of the calendar. The script then retries up to three times; if that fails, the run is skipped without error (warning in the log) and the last published file stays online. To keep GitHub from disabling the schedule after 60 days of inactivity, the workflow re-enables itself on every scheduled run.

Alternatively locally via cron and your own web space:

```cron
0 */12 * * * $HOME/concert-news/concert_news_ics.py -o /path/to/webroot/konzerte.ics
```

For a one-off import, just double-click the `.ics` file to open it in Calendar.app.

## Note

If concert-news.de changes its page format, the script finds no events and exits with an error.
