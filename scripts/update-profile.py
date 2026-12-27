"""Daily profile update: latest podcast episode, podcast cover, streak card.

Images are saved in assets/ so the README never waits on another site.
If a site is down, the last saved copy stays in place.
"""
import datetime
import json
import pathlib
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
SHOW = "https://podcasts.apple.com/us/podcast/id1601084785"
LOOKUP = "https://itunes.apple.com/lookup?id=1601084785&entity=podcast"
CALENDAR = "https://github.com/users/jumpei-kurata/contributions?from={0}-01-01&to={0}-12-31"
FIRST_YEAR = 2021  # year of the first contribution


def get(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "profile-updater"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(5)


def show_info():
    return json.loads(get(LOOKUP))["results"][0]


def update_episode():
    item = ET.fromstring(get(show_info()["feedUrl"])).find("channel/item")
    title = item.findtext("title").strip()
    link = item.findtext("link")
    guid = item.find("guid")
    if not link and guid is not None and guid.get("isPermaLink") != "false":
        link = guid.text
    block = f"<!-- PODCAST_EPISODE_START -->\n🎧 **[{title}]({link or SHOW})**\n<!-- PODCAST_EPISODE_END -->"
    text = README.read_text(encoding="utf-8")
    new, n = re.subn(r"<!-- PODCAST_EPISODE_START -->.*?<!-- PODCAST_EPISODE_END -->",
                     lambda _: block, text, flags=re.DOTALL)
    if n != 1:
        raise ValueError("episode markers not found in README")
    README.write_text(new, encoding="utf-8")


def update_cover():
    data = get(show_info()["artworkUrl600"])
    if not data.startswith((b"\xff\xd8", b"\x89PNG")):
        raise ValueError("cover is not an image")
    (ROOT / "assets/podcast.jpg").write_bytes(data)


def read_year(year):
    """Return {date: count} from GitHub's public contribution calendar."""
    html = get(CALENDAR.format(year)).decode()
    dates = {}
    for cell in re.findall(r"<td[^>]*data-date[^>]*>", html):
        dates[re.search(r'\bid="([^"]+)"', cell)[1]] = re.search(r'data-date="([^"]+)"', cell)[1]
    days = {}
    for cell_id, count in re.findall(
            r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>\s*(No|[\d,]+) contributions? on', html):
        day = datetime.date.fromisoformat(dates[cell_id])
        days[day] = 0 if count == "No" else int(count.replace(",", ""))
    shown = re.search(r"([\d,]+)\s+contributions?\s+in\s+\d{4}", html)
    if len(days) < 365 or not shown or sum(days.values()) != int(shown[1].replace(",", "")):
        raise ValueError(f"calendar for {year} does not add up")
    return days


def streaks(days, today):
    """Return (current, longest) as (length, first day, last day)."""
    best = run = (0, None, None)
    for day in sorted(d for d in days if d <= today):
        if days[day]:
            run = (run[0] + 1, run[1] or day, day)
            if run[0] >= best[0]:
                best = run
        elif day != today:  # today can still get a contribution
            run = (0, None, None)
    return run, best


def update_streak():
    today = datetime.datetime.now(datetime.timezone.utc).date()
    days = {}
    for year in range(FIRST_YEAR, today.year + 1):
        days.update(read_year(year))
    current, longest = streaks(days, today)
    first = min(d for d in days if days[d])

    def day(d, with_year=False):
        text = f"{d:%b} {d.day}"
        return f"{text}, {d.year}" if with_year or d.year != today.year else text

    def period(run):
        return f"{day(run[1])} - {day(run[2])}" if run[0] else "-"

    def column(x, colour, number, label, dates, dates_y):
        return f"""
  <text x="{x}" y="80" fill="{colour}" font-size="28" font-weight="700">{number}</text>
  <text x="{x}" y="{dates_y - 30}" fill="{colour}" font-size="14">{label}</text>
  <text x="{x}" y="{dates_y}" fill="#38BDAE" font-size="12">{dates}</text>"""

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="495" height="195" viewBox="0 0 495 195" role="img" font-family="'Segoe UI', Ubuntu, sans-serif" text-anchor="middle">
  <title>{sum(days.values()):,} contributions, current streak {current[0]} days, longest streak {longest[0]} days</title>
  <rect width="495" height="195" rx="4.5" fill="#1A1B27"/>
  <path d="M165 28V170M330 28V170" stroke="#E4E2E2"/>
  <circle cx="247.5" cy="71" r="40" fill="none" stroke="#70A5FD" stroke-width="5"/>
  <ellipse cx="247.5" cy="32" rx="13" ry="18" fill="#1A1B27"/>
  <path transform="translate(235.5 19.5)" fill="#70A5FD" d="M13.5.7s.7 2.6.7 4.8c0 2-1.3 3.7-3.4 3.7S7.200 7.500 7.200 5.500v-.4C5.200 7.500 4 10.600 4 14a8 8 0 0 0 16 0c0-5.400-2.600-10.200-6.500-13.300ZM11.700 19c-1.800 0-3.200-1.400-3.200-3.100 0-1.600 1-2.800 2.800-3.200 1.800-.3 3.600-1.200 4.600-2.500.4 1.300.6 2.600.6 4 0 2.700-2.100 4.800-4.800 4.800Z"/>{
        column(82.5, "#70A5FD", f"{sum(days.values()):,}", "Total Contributions", f"{day(first, True)} - Present", 146)}{
        column(247.5, "#BF91F3", current[0], "Current Streak", period(current), 166)}{
        column(412.5, "#70A5FD", longest[0], "Longest Streak", period(longest), 146)}
</svg>
"""
    ET.fromstring(svg)
    (ROOT / "assets/streak.svg").write_text(svg, encoding="utf-8")


failed = False
for step in (update_episode, update_cover, update_streak):
    try:
        step()
        print("ok", step.__name__)
    except Exception as e:  # one site being down must not stop the others
        failed = True
        print(f"::warning::{step.__name__} failed, keeping the last copy: {e}")
if "--strict" in sys.argv and failed:
    sys.exit(1)
