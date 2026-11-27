#!/usr/bin/env python3
"""Konzertkalender von concert-news.de (Hamburg) als iCalendar-Datei (.ics) exportieren.

Die Seite hat weder API noch iCal-Export; der Kalender ist eine Liste von Zeilen der Form
    <div>17.12.2026 – Künstler [– Tour] – Location</div>
Daraus werden Ganztagstermine erzeugt.
"""

import argparse
import datetime as dt
import difflib
import hashlib
import html
import re
import sys
import time
import urllib.request

URL = "https://www.concert-news.de/konzertkalender/"
CITY = "Hamburg"
LINE_RE = re.compile(r"<div>(\d{2})\.(\d{2})\.(\d{4}) – (.*?)</div>")
TAG_RE = re.compile(r"<[^>]+>")
PRESENTS_RE = re.compile(r"^\s*präsentiert:\s*", re.IGNORECASE)
HEAD_SPLIT_RE = re.compile(r"\s[-–|+]\s|[:(]")
SIMILARITY = 0.85
RETRIES = 3
RETRY_DELAY = 30  # Sekunden
EXIT_BLOCKED = 3


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (concert-news-ics)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse(page):
    events = []
    for d, m, y, rest in LINE_RE.findall(page):
        text = html.unescape(TAG_RE.sub("", rest))
        # Von concert-news präsentierte Konzerte haben ein Logo + "präsentiert:" vorangestellt
        presented = bool(PRESENTS_RE.match(text))
        parts = PRESENTS_RE.sub("", text).split(" – ")
        if len(parts) < 2:
            continue
        try:
            date = dt.date(int(y), int(m), int(d))
        except ValueError:
            continue
        # Letzter Teil ist die Location, alles davor Künstler/Tour (kann selbst " – " enthalten)
        events.append({"date": date, "title": " – ".join(parts[:-1]).strip(), "venue": parts[-1].strip(),
                       "presented": presented})
    return events


def norm(text):
    # Nur Buchstaben/Ziffern, klein – gleicht Schreibweisen wie "Mother’s"/"Mother´S" an
    return "".join(ch for ch in text.lower() if ch.isalnum())


def same_event(a, b):
    """Gleicher Tag + Location und Titel praktisch gleich (Groß/klein, Tour-Zusatz, Tippfehler)."""
    ta, tb = norm(a["title"]), norm(b["title"])
    if ta.startswith(tb) or tb.startswith(ta):
        return True
    ha = norm(HEAD_SPLIT_RE.split(a["title"])[0])
    hb = norm(HEAD_SPLIT_RE.split(b["title"])[0])
    return difflib.SequenceMatcher(None, ha, hb).ratio() >= SIMILARITY


def dedupe(events):
    """Doppelte Einträge zusammenführen; der ausführlichste Titel bleibt."""
    kept, dropped = [], []
    for ev in events:
        for k in kept:
            if k["date"] == ev["date"] and norm(k["venue"]) == norm(ev["venue"]) and same_event(k, ev):
                k["presented"] |= ev["presented"]
                if len(ev["title"]) > len(k["title"]):
                    k["title"], ev = ev["title"], dict(ev, title=k["title"])
                dropped.append((ev, k))
                break
        else:
            kept.append(dict(ev))
    return kept, dropped


def matches(text, patterns):
    return not patterns or any(re.search(p, text, re.IGNORECASE) for p in patterns)


def ics_escape(text):
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line):
    # RFC 5545: Zeilen auf 75 Oktette umbrechen, ohne UTF-8-Zeichen zu zerteilen
    out, cur = [], ""
    for ch in line:
        if len((cur + ch).encode("utf-8")) > (75 if not out else 74):
            out.append(cur)
            cur = ""
        cur += ch
    out.append(cur)
    return "\r\n ".join(out)


def event_uid(ev):
    """Stabile UID aus Datum, Location und Künstler (ohne Tour-Zusatz, Groß/klein, Satzzeichen).

    Ändert die Seite nur den Tour-Zusatz oder die Schreibweise, bleibt die UID gleich.
    """
    artist = norm(HEAD_SPLIT_RE.split(ev["title"])[0]) or norm(ev["title"])
    key = f"{ev['date']}|{norm(ev['venue'])}|{artist}".encode("utf-8")
    return hashlib.sha1(key).hexdigest() + "@concert-news-ics"


def to_ics(events, name):
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//concert-news-ics//DE",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{ics_escape(name)}",
        "X-WR-TIMEZONE:Europe/Berlin",
        "REFRESH-INTERVAL;VALUE=DURATION:PT12H",
        "X-PUBLISHED-TTL:PT12H",
    ]
    seen = {}
    for ev in events:
        uid = event_uid(ev)
        # Kollision (nur ohne Dedupe denkbar): laufende Nummer anhängen
        seen[uid] = seen.get(uid, 0) + 1
        if seen[uid] > 1:
            uid = uid.replace("@", f"-{seen[uid]}@", 1)
        lines += [
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{ev['date']:%Y%m%d}",
            f"DTEND;VALUE=DATE:{ev['date'] + dt.timedelta(days=1):%Y%m%d}",
            f"SUMMARY:{ics_escape(ev['title'])}",
            f"LOCATION:{ics_escape(ev['venue'] + ', ' + CITY)}",
            f"URL:{URL}",
            *(["DESCRIPTION:concert-news.de präsentiert"] if ev["presented"] else []),
            "TRANSP:TRANSPARENT",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold(l) for l in lines) + "\r\n"


def main():
    ap = argparse.ArgumentParser(description="concert-news.de Konzertkalender als .ics exportieren")
    ap.add_argument("-o", "--output", default="-", help="Ausgabedatei (Standard: stdout)")
    ap.add_argument("-a", "--artist", action="append", default=[],
                    help="Nur Künstler/Titel, die auf diese Regex passen (mehrfach möglich)")
    ap.add_argument("-v", "--venue", action="append", default=[],
                    help="Nur Locations, die auf diese Regex passen (mehrfach möglich)")
    ap.add_argument("--all", action="store_true", help="Auch vergangene Termine aufnehmen")
    ap.add_argument("--name", default="Konzerte Hamburg (concert-news.de)", help="Kalendername")
    ap.add_argument("--no-dedupe", action="store_true", help="Doppelte Einträge nicht zusammenführen")
    ap.add_argument("--show-dupes", action="store_true", help="Zusammengeführte Doppelungen auf stderr ausgeben")
    ap.add_argument("--input", help="Lokale HTML-Datei statt Abruf der Webseite")
    args = ap.parse_args()

    if args.input:
        with open(args.input, encoding="utf-8") as f:
            events = parse(f.read())
    else:
        page = ""
        # Die Seite liefert gelegentlich kurzzeitig keinen Kalender – dann erneut versuchen
        for attempt in range(1, RETRIES + 1):
            try:
                page = fetch(URL)
                events = parse(page)
                if events:
                    break
                print(f"Versuch {attempt}: keine Termine ({len(page)} Bytes: {page[:200]!r})", file=sys.stderr)
            except OSError as e:
                events = []
                print(f"Versuch {attempt}: {e}", file=sys.stderr)
            if attempt < RETRIES:
                time.sleep(RETRY_DELAY)

    if not events:
        if not args.input and "Konzertkalender" not in page:
            # Statt der Seite kam z. B. eine Bot-Schutz-Seite – vorübergehend, kein Formatproblem
            print("Seite nicht erreichbar (Bot-Schutz?) – keine Ausgabe erzeugt", file=sys.stderr)
            sys.exit(EXIT_BLOCKED)
        sys.exit("Keine Termine gefunden – hat sich das Seitenformat geändert?")

    if not args.no_dedupe:
        events, dropped = dedupe(events)
        if args.show_dupes:
            for ev, k in dropped:
                print(f"{ev['date']}  {k['venue']}:  „{ev['title']}“ → „{k['title']}“", file=sys.stderr)
        print(f"{len(dropped)} Doppelungen zusammengeführt", file=sys.stderr)

    today = dt.date.today()
    events = [e for e in events
              if (args.all or e["date"] >= today)
              and matches(e["title"], args.artist)
              and matches(e["venue"], args.venue)]
    events.sort(key=lambda e: (e["date"], e["venue"], e["title"]))

    ics = to_ics(events, args.name)
    if args.output == "-":
        sys.stdout.write(ics)
    else:
        with open(args.output, "w", encoding="utf-8", newline="") as f:
            f.write(ics)
        print(f"{len(events)} Termine → {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
