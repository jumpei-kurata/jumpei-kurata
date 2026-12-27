"""Save the README badges as SVG files in assets/badges.

Loading ~30 badges live from shields.io made some of them fail at random,
so the README uses these local copies. To add a badge, add a line to BADGES
and run: python3 scripts/build-badges.py
"""
import base64
import pathlib
import re
import time
import urllib.parse
import urllib.request

OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "badges"

# Brands no longer in the current simple-icons set are read from an older release.
OLD_ICONS = "https://cdn.jsdelivr.net/npm/simple-icons@11.0.0/icons/{}.svg"

# file name: (text, background, logo or None, logo colour, "old" if from OLD_ICONS)
BADGES = {
    "linkedin": ("LinkedIn", "0A66C2", "linkedin", "white", "old"),
    "x": ("Profile", "1D9BF0", "x", "white", ""),
    "x-follow": ("Follow", "1D9BF0", "x", "white", ""),
    "neetcode": ("NeetCode", "00BF63", "leetcode", "white", ""),
    "apple-podcasts": ("Apple Podcasts", "9933CC", "applepodcasts", "white", ""),
    "gmail": ("Gmail", "EA4335", "gmail", "white", ""),
    "slack": ("Join Community", "4A154B", "slack", "white", "old"),
    "azure-openai": ("Azure OpenAI", "0078D4", "microsoftazure", "white", "old"),
    "rag": ("RAG", "6366F1", None, "white", ""),
    "github-copilot": ("GitHub Copilot", "24292F", "githubcopilot", "white", ""),
    "claude-code": ("Claude Code", "D97706", "anthropic", "white", ""),
    "mcp": ("MCP", "374151", "modelcontextprotocol", "white", ""),
    "gemini": ("Gemini", "4285F4", "googlegemini", "white", ""),
    "python": ("Python", "3776AB", "python", "white", ""),
    "typescript": ("TypeScript", "3178C6", "typescript", "white", ""),
    "javascript": ("JavaScript", "F7DF1E", "javascript", "black", ""),
    "swift": ("Swift", "F05138", "swift", "white", ""),
    "dart": ("Dart", "0175C2", "dart", "white", ""),
    "java": ("Java", "ED8B00", "openjdk", "white", ""),
    "sql": ("SQL", "4479A1", None, "white", ""),
    "azure": ("Azure", "0078D4", "microsoftazure", "white", "old"),
    "aws": ("AWS", "FF9900", "amazonaws", "white", "old"),
    "google-cloud": ("Google Cloud", "4285F4", "googlecloud", "white", ""),
    "terraform": ("Terraform", "7B42BC", "terraform", "white", ""),
    "docker": ("Docker", "2496ED", "docker", "white", ""),
    "github-actions": ("GitHub Actions", "2088FF", "githubactions", "white", ""),
    "swiftui": ("SwiftUI", "0D96F6", "swift", "white", ""),
    "flutter": ("Flutter", "02569B", "flutter", "white", ""),
    "vue": ("Vue.js", "4FC08D", "vuedotjs", "white", ""),
    "elasticsearch": ("Elasticsearch", "005571", "elasticsearch", "white", ""),
    "playwright": ("Playwright", "2EAD33", "playwright", "white", "old"),
    "git": ("Git", "F05032", "git", "white", ""),
    "az-104": ("AZ-104 Azure Administrator", "0078D4", "microsoftazure", "white", "old"),
    "oracle-java": ("Oracle Java SE 11 Silver", "F80000", "oracle", "white", "old"),
}


def get(url):
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "badge-builder"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode()
        except OSError:
            if attempt == 4:
                raise
            time.sleep(2 * (attempt + 1))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (text, colour, logo, logo_colour, source) in BADGES.items():
        label = urllib.parse.quote(text.replace("-", "--").replace(" ", "_"))
        params = {"style": "for-the-badge"}
        if logo and source == "old":
            icon = get(OLD_ICONS.format(logo)).replace("<svg ", f'<svg fill="{logo_colour}" ', 1)
            params["logo"] = "data:image/svg+xml;base64," + base64.b64encode(icon.encode()).decode()
        elif logo:
            params.update(logo=logo, logoColor=logo_colour)
        svg = get(f"https://img.shields.io/badge/{label}-{colour}?{urllib.parse.urlencode(params)}")
        if not svg.startswith("<svg") or re.search(r"<script|\son\w+=", svg):
            raise SystemExit(f"{name}: unexpected response")
        if logo and "<image" not in svg:
            raise SystemExit(f"{name}: logo '{logo}' is missing")
        (OUT / f"{name}.svg").write_text(svg)
        print("ok", name)


if __name__ == "__main__":
    main()
