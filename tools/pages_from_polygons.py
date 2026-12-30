#!/usr/bin/env python3
"""Bring traced pages to the form every mushaf here ships in.

Reads the pages and the polygon JSON of one mushaf and writes, without touching the drawing:

* the `ayahPolygon` paths of each page, from the `polygon` field of `json/NNN.json`;
* `ayah:x` and `ayah:y` on the numeral of every ayah marker, from the `x` and `y` fields;
* one `NNN-surahS.svg` per surah on a page that holds ayahs of more than one surah: the same
  page with a `viewBox` cut in the blank space above the next surah's name.

hafs/kfgqpc-1405 is built this way: build_word_bundle_polygons.py writes the JSON, then

    python3 tools/pages_from_polygons.py <pages> mushafs/hafs/kfgqpc-1405/json <out> --prefix quran.ws:hafs-kfgqpc-1405-svg:v3.0.0:

Needs `rsvg-convert` on PATH, plus `numpy` and `Pillow`.
"""
import argparse
import io
import json
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
ROWS = 4  # raster rows per unit of the page


def path_data(polygon):
    """The JSON `polygon`, either shape, as SVG path data."""
    if polygon.lstrip().startswith("M"):
        return polygon
    n = NUMBER.findall(polygon)
    return "M " + " L ".join("%s %s" % (n[i], n[i + 1]) for i in range(0, len(n), 2)) + " Z"


def ink_rows(svg):
    png = subprocess.run(["rsvg-convert", "--unlimited", "-h", str(550 * ROWS)],
                         input=svg.encode(), capture_output=True, check=True).stdout
    return (np.asarray(Image.open(io.BytesIO(png)).convert("RGBA"))[:, :, 3] > 16).sum(1)


def blank_middle(rows, top, bottom):
    """The middle of the longest stretch without ink between two heights of the page."""
    i, end = max(0, int(top * ROWS)), min(len(rows), int(bottom * ROWS))
    best, middle = 0, None
    while i < end:
        k = i
        while k < end and not rows[k]:
            k += 1
        if k - i > best:
            best, middle = k - i, (i + k) / 2 / ROWS
        i = k + 1
    if middle is None:
        raise SystemExit("no blank row between %s and %s" % (top, bottom))
    return round(middle, 2)


def finish(svg, ayahs):
    by_key = {(a["surahNumber"], a["ayahNumber"]): a for a in ayahs}

    def polygon(match):
        tag = match[0]
        key = int(re.search(r' surah="(\d+)"', tag)[1]), int(re.search(r' ayah="(\d+)"', tag)[1])
        return re.sub(r' d="[^"]*"', ' d="%s"' % path_data(by_key[key]["polygon"]), tag)

    svg, count = re.subn(r'<path class="ayahPolygon"[^>]*>', polygon, svg)
    assert count == len(ayahs)

    # A mark belongs to the ayah whose x, y is the centre of its ornament.
    m = [float(v) for v in re.search(r'<g transform="matrix\(([^)]*)\)', svg)[1].split()]
    marks, left = svg.split('<g class="ayah-mark">'), list(ayahs)
    for i in range(1, len(marks)):
        at = re.search(r'class="ayah-mark-ornament" transform="translate\(([-\d.]+) ([-\d.]+)\)', marks[i])
        x, y = float(at[1]) * m[0] + m[4], float(at[2]) * m[3] + m[5]
        a = min(left, key=lambda a: (a["x"] - x) ** 2 + (a["y"] - y) ** 2)
        assert (a["x"] - x) ** 2 + (a["y"] - y) ** 2 < 0.36
        left.remove(a)
        cut = marks[i].index("</g>") + 4
        numeral = re.sub(r'(<g transform="[^"]*")', r'\1 ayah:x="%s" ayah:y="%s"' % (a["x"], a["y"]),
                         marks[i][cut:], count=1)
        marks[i] = marks[i][:cut] + numeral
    return '<g class="ayah-mark">'.join(marks)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("pages", type=Path)
    p.add_argument("json", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--prefix", required=True, help="the start of dc:identifier, before the page number")
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    head = {s["number"]: s["headerPosition"] for s in json.loads((args.json / "surah.json").read_text())}
    for page in sorted(args.pages.glob("[0-9][0-9][0-9].svg")):
        n = page.stem
        ayahs = json.loads((args.json / (n + ".json")).read_text())
        svg = finish(page.read_text(), ayahs)
        svg = re.sub(r"(<dc:identifier>)[^<]*", lambda m: m[1] + args.prefix + n, svg)
        (args.out / (n + ".svg")).write_text(svg)
        surahs = sorted({a["surahNumber"] for a in ayahs})
        if len(surahs) < 2:
            continue
        rows, cuts = ink_rows(svg), [0.0]
        for this, following in zip(surahs, surahs[1:]):
            low = max(float(v) for a in ayahs if a["surahNumber"] == this
                      for v in NUMBER.findall(a["polygon"])[1::2])
            cuts.append(blank_middle(rows, low - 8, head[following]))
        for s, top, bottom in zip(surahs, cuts, cuts[1:] + [550.0]):
            part = svg.replace('viewBox="0 0 345 550"', 'viewBox="0 %g 345 %g"' % (top, round(bottom - top, 2)), 1)
            part = re.sub(r"(page |:)%s</" % n, r"\g<1>%s-surah%d</" % (n, s), part)
            (args.out / ("%s-surah%d.svg" % (n, s))).write_text(part)


if __name__ == "__main__":
    main()
