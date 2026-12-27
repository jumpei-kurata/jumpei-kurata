"""Daily profile update: latest podcast episode, podcast cover, streak card.

Images are saved in assets/ so the README never waits on another site.
If a site is down, the last saved copy stays in place.
"""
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
STREAK = "https://streak-stats.demolab.com/?user=jumpei-kurata&theme=tokyonight&hide_border=true"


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


def update_streak():
    svg = get(STREAK).decode()
    if "<svg" not in svg[:200] or "Longest Streak" not in svg or re.search(r"<script|\son\w+=", svg):
        raise ValueError("unexpected streak card")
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
