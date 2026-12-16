"""Download the typefaces the arcade's own theme renderers (tools/themes/) draw from, from github.com/google/fonts.
Run: python tools/fetch_fonts.py
Writes to ARCADE_FONTS (default E:/tmp/grim/fonts). All are SIL OFL 1.1 (OFL.txt, credits.txt).
"""
import os
import urllib.request

OUT = os.environ.get("ARCADE_FONTS", "E:/tmp/grim/fonts")
BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FONTS = {
    "ChakraPetch-SemiBold.ttf": "chakrapetch/ChakraPetch-SemiBold.ttf",   # Ghost callouts and HUD face
    "Jura.ttf": "jura/Jura%5Bwght%5D.ttf",   # Facet callouts and HUD face
    "Michroma-Regular.ttf": "michroma/Michroma-Regular.ttf",   # Praetor callouts
    "Saira.ttf": "saira/Saira%5Bwdth,wght%5D.ttf",   # Praetor HUD face
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, path in FONTS.items():
        dest = os.path.join(OUT, name)
        if not os.path.exists(dest):
            urllib.request.urlretrieve(BASE + path, dest)
        print(name, os.path.getsize(dest))
