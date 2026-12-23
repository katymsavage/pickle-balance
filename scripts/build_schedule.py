#!/usr/bin/env python3
"""Build the public schedule (schedule/schedule.json) from a raw Google Calendar export.

Usage:
    python3 scripts/build_schedule.py RAW_EVENTS.json [--today YYYY-MM-DD]
    python3 scripts/build_schedule.py --links-only

--links-only re-applies the "direct_links" from the config to the existing
schedule/schedule.json (no calendar export needed), e.g. after adding this
week's OpenCourt links.

RAW_EVENTS.json is a JSON list of Google Calendar events (each with "summary",
"start" and "end"; optional "status" and "transparency"). It holds private details, so keep it
OUTSIDE this repository and never commit it.

Privacy rules (see scripts/schedule_config.json):
  * Events whose title matches a class rule are published with the class's
    public details from the config (never the event's description or guests).
  * Every other timed event is published only as an anonymous "Booked"
    time block: no title, no names.
  * All-day events and events marked "Free" (transparency: transparent)
    are dropped.
  * Canceled events are dropped: ones deleted in Google Calendar (status
    "cancelled") and ones she keeps but renames, e.g. "Cancelled Joe B at
    Chipshot" or "CANCELED - lesson" (any spelling of "cancel" in the title).
  * Days inside a "hidden_dates" range (e.g. a vacation) are left off
    entirely, classes included.
"""
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "scripts" / "schedule_config.json"
OUT = ROOT / "schedule" / "schedule.json"


def parse_dt(value, tz):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=tz)
    return dt.astimezone(tz)


CANCELLED = re.compile(r"\bcancel(?:l?ed|lation)?\b", re.I)


def is_cancelled(ev):
    return ev.get("status") == "cancelled" or bool(CANCELLED.search(ev.get("summary") or ""))


def is_hidden_date(d, cfg):
    """True if d falls in one of the config's "hidden_dates" ranges (inclusive)."""
    iso = d.isoformat()
    return any(r["from"] <= iso <= r["to"] for r in cfg.get("hidden_dates", []))


def classify(summary, cfg):
    s = " ".join(summary.lower().split())
    for rule in cfg["classes"]:
        if any(m in s for m in rule["match"]):
            return "class", rule
    for pat in cfg["booked_patterns"]:
        if re.search(pat, s):
            return "booked", None
    return None, None


def apply_direct_links(events, cfg):
    """Point a class's Sign up at its own OpenCourt page when a direct link is configured."""
    for item in events:
        if item.get("kind") != "class" or not item.get("key"):
            continue
        for link in cfg.get("direct_links", []):
            if (link["key"] == item["key"] and link["date"] == item["date"]
                    and link.get("start", item["start"]) == item["start"]):
                item["signup"] = link["url"]
                break
    return events


def build(raw_events, cfg, today):
    tz = ZoneInfo(cfg["timezone"])
    horizon = today + timedelta(days=cfg["days_ahead"])
    out = []
    for ev in raw_events:
        if is_cancelled(ev):
            continue  # canceled: never shown, never counted as Booked
        start, end = ev.get("start", {}), ev.get("end", {})
        if "dateTime" not in start or "dateTime" not in end:
            continue  # all-day events are always private
        kind, rule = classify(ev.get("summary", ""), cfg)
        if kind is None:
            # Any other timed event blocks her time: show it as an anonymous
            # "Booked" block, unless it is marked Free in Google Calendar.
            if ev.get("transparency") == "transparent":
                continue
            kind = "booked"
        s, e = parse_dt(start["dateTime"], tz), parse_dt(end["dateTime"], tz)
        if not (today <= s.date() <= horizon):
            continue
        if is_hidden_date(s.date(), cfg):
            continue  # e.g. vacation: the whole day is left off the page
        item = {
            "date": s.date().isoformat(),
            "start": s.strftime("%H:%M"),
            "end": e.strftime("%H:%M"),
            "kind": kind,
        }
        if kind == "class":
            title = rule["title"]
            if rule.get("title_from_event"):
                # e.g. "Master Drives with Evan" -> theme "Drives"
                m = re.match(r"\s*master\s+(.+?)(?:\s+with\b.*)?$", ev["summary"], re.I)
                if m and m.group(1).strip().lower() not in ("class",):
                    title = f"{rule['title']}: {m.group(1).strip()}"
            item.update({k: rule.get(k) for k in ("coaches", "level", "price", "location", "blurb", "signup", "signup_label")})
            item["title"] = title
            item["key"] = rule.get("key")
        out.append(item)
    out.sort(key=lambda x: (x["date"], x["start"]))
    apply_direct_links(out, cfg)
    return {
        "updated": datetime.now(tz).strftime("%Y-%m-%dT%H:%M"),
        "from": today.isoformat(),
        "to": horizon.isoformat(),
        "contact_phone": cfg["contact_phone"],
        "early_roster_note": cfg["early_roster_note"],
        "offerings": cfg["offerings"],
        "events": out,
    }


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    cfg = json.loads(CONFIG.read_text())
    if args[0] == "--links-only":
        data = json.loads(OUT.read_text())
        titles = {r["title"]: r for r in cfg["classes"]}
        for item in data["events"]:
            if item.get("kind") != "class":
                continue
            base = item["title"].split(":")[0]
            rule = titles.get(base)
            if rule:
                item["key"] = rule.get("key")
                item["signup"] = rule.get("signup")  # reset, then apply direct links
        apply_direct_links(data["events"], cfg)
        OUT.write_text(json.dumps(data, indent=2) + "\n")
        n = sum(1 for e in data["events"] if "/schedule/event/" in (e.get("signup") or ""))
        print(f"Updated {OUT.relative_to(ROOT)}: {n} classes now link straight to their sign-up page")
        return
    tz = ZoneInfo(cfg["timezone"])
    today = datetime.now(tz).date()
    if "--today" in args:
        today = date.fromisoformat(args[args.index("--today") + 1])
    raw = json.loads(Path(args[0]).read_text())
    if isinstance(raw, dict):
        raw = raw.get("events", [])
    data = build(raw, cfg, today)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, indent=2) + "\n")
    n_class = sum(e["kind"] == "class" for e in data["events"])
    n_booked = sum(e["kind"] == "booked" for e in data["events"])
    print(f"Wrote {OUT.relative_to(ROOT)}: {n_class} classes, {n_booked} booked blocks, "
          f"{len(raw) - n_class - n_booked} private events left out")


if __name__ == "__main__":
    main()
