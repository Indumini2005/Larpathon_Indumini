"""Build the browser version with pygbag and copy it into server/static/.

    python build.py

Then commit server/static/ and push - Railway serves it.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GAME = ROOT / "game"
OUT = GAME / "build" / "web"
STATIC = ROOT / "server" / "static"


PAGE_STYLE = """<style>
  html, body { margin: 0; height: 100%; overflow: hidden;
               background: radial-gradient(ellipse at center, #16395c 0%, #07111f 100%) !important; }
</style>
"""


def fit_to_window(page):
    """pygbag's default page only gives the game half the window width (gui_divider: 2)
    and has a light-blue background. Make the canvas fill the window (keeping 16:9) and
    blend the letterbox bars with the game's colours."""
    html = page.read_text(encoding="utf-8")
    html, n = re.subn(r"gui_divider\s*:\s*\d+", "gui_divider : 1", html)
    if n == 0:
        print("WARNING: gui_divider not found - the canvas may not fill the window")
    html = html.replace("background-color:powderblue;", "background-color:#07111f;")
    if "</head>" in html:
        html = html.replace("</head>", PAGE_STYLE + "</head>", 1)
    page.write_text(html, encoding="utf-8")
    print("Patched", page.name, "to fill the browser window")


def main():
    for cache in GAME.rglob("__pycache__"):
        shutil.rmtree(cache, ignore_errors=True)
    if (GAME / "build").exists():
        shutil.rmtree(GAME / "build")

    subprocess.check_call([sys.executable, "-m", "pygbag", "--build", "--title", "AquaDay", str(GAME)])

    if not (OUT / "index.html").exists():
        sys.exit("pygbag did not produce " + str(OUT / "index.html"))

    fit_to_window(OUT / "index.html")

    if STATIC.exists():
        shutil.rmtree(STATIC)
    shutil.copytree(OUT, STATIC)
    print("\nCopied browser build to", STATIC)
    for f in sorted(STATIC.iterdir()):
        print("  ", f.name, f.stat().st_size, "bytes")
    print("\nTest locally:  python -m server   ->  http://localhost:8000")


if __name__ == "__main__":
    main()
