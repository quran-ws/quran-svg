#!/usr/bin/env python3
"""Ayah polygons for a mushaf that ships as a quran-svg-elements word bundle (hafs/kfgqpc-1405).

    python3 tools/build_word_bundle_polygons.py BUNDLE_DIR OUT_DIR [--jobs 3]

BUNDLE_DIR is the unpacked word bundle (pages/, index/). OUT_DIR gets NNN.json,
NNN-surahS.json, markers.json and surah.json, in the form of mushafs/*/*/json.

``build_ayah_polygons.py`` reads only markers and ink. It cannot serve this mushaf: a numeral
can stand at the start of a line whose words belong to the next ayah. The word bundle names
the ayah of every word and marker, so this script takes them from there:

* a text line is a band. Its limits are the rows with the least ink between two lines;
* on pages 3-604 a band is tiled from margin to margin, right to left, one rectangle per
  ayah. On pages 1-2 a band is as wide as its own text;
* the border between two ayahs is left of the first one's marker: halfway to the next word,
  or the marker's edge when the two touch;
* surah name and basmalah lines have no polygon.

Needs rsvg-convert, numpy and OpenCV.
"""
import argparse
import json
import os
import re
import statistics
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from multiprocessing import Pool

import cv2
import numpy as np

NS = "{http://www.w3.org/2000/svg}"
Z = 4                  # raster pixels per page unit
PAD_OPENING = 5.0      # side padding of a line on pages 1-2
WIDTH, HEIGHT = 345.0, 550.0


def transform(text):
    """(a, b, c, d, e, f) of an SVG transform list."""
    m = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    for name, args in re.findall(r"(\w+)\(([^)]*)\)", text or ""):
        v = [float(x) for x in re.split(r"[\s,]+", args.strip())]
        if name == "matrix":
            n = tuple(v)
        elif name == "translate":
            n = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            n = (v[0], 0, 0, v[-1], 0, 0)
        else:
            raise ValueError("transform " + name)
        a, b, c, d, e, f = m
        m = (a * n[0] + c * n[1], b * n[0] + d * n[1], a * n[2] + c * n[3],
             b * n[2] + d * n[3], a * n[4] + c * n[5] + e, b * n[4] + d * n[5] + f)
    return m


def path_box(d):
    """Box of a path (control points included). Knows M, L, C, c and Z, which the bundle uses."""
    xs, ys, x, y, start = [], [], 0.0, 0.0, (0.0, 0.0)
    for cmd, args in re.findall(r"([A-DF-Za-df-z])([^A-DF-Za-df-z]*)", d):
        v = [float(n) for n in re.findall(r"-?(?:\d+\.?\d*|\.\d+)(?:[eE]-?\d+)?", args)]
        if cmd in "Zz":
            x, y = start
            continue
        if cmd not in "MLCc":
            raise ValueError("path command " + cmd)
        step = 6 if cmd in "Cc" else 2
        for i in range(0, len(v), step):
            seg = v[i:i + step]
            if cmd == "c":
                seg = [n + (x if j % 2 == 0 else y) for j, n in enumerate(seg)]
            xs += seg[0::2]
            ys += seg[1::2]
            x, y = seg[-2], seg[-1]
            if cmd == "M" and i == 0:
                start = (x, y)
    return min(xs), min(ys), max(xs), max(ys)


def box_in(element, matrix_text):
    """Box, in page units, of every path under ``element``; ``matrix_text`` holds the outer transforms."""
    boxes = []

    def walk(node, chain):
        chain = chain + " " + node.get("transform", "")
        if node.tag == NS + "path":
            a, b, c, d, e, f = transform(chain)
            x0, y0, x1, y1 = path_box(node.get("d"))
            px = [a * x + c * y + e for x in (x0, x1) for y in (y0, y1)]
            py = [b * x + d * y + f for x in (x0, x1) for y in (y0, y1)]
            boxes.append((min(px), min(py), max(px), max(py)))
        for child in node:
            walk(child, chain)

    walk(element, matrix_text)
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def read_page(bundle, page):
    """(words, markers, header_lines, headers) of one page, all boxes in viewBox units."""
    root = ET.parse(os.path.join(bundle, "pages", "%03d.svg" % page)).getroot()
    assert root.get("viewBox") == "0 0 345 550", (page, root.get("viewBox"))
    with open(os.path.join(bundle, "index", "by-page", "%03d.json" % page), encoding="utf-8") as fh:
        words = [dict(key=tuple(map(int, w["ayah_key"].split(":"))), line=w["line"], box=w["box"])
                 for w in json.load(fh)["words"]]
    frame = root.find(NS + "g")
    outer = frame.get("transform", "")
    markers, header_lines, headers = {}, set(), {}
    for group in frame:
        if group.get("id") == "ayah_markers":
            for mark in group:
                key = tuple(map(int, mark.get("data-ayah-key").split(":")))
                ornament = mark.find(NS + "g")          # the numeral lies inside the ornament
                markers[key] = box_in(ornament, outer)
        elif group.get("id") == "content":
            for line in group:
                number = int(line.get("data-line"))
                for node in line.iter(NS + "g"):
                    if node.get("class") in ("surah-name", "basmalah"):
                        header_lines.add(number)
                    if node.get("class") == "surah-name":
                        headers[int(node.get("data-sid"))] = box_in(
                            node, outer + " " + line.get("transform", ""))
    return words, markers, header_lines, headers


def render(path):
    with tempfile.TemporaryDirectory() as tmp:
        png = os.path.join(tmp, "p.png")
        subprocess.run(["rsvg-convert", "-z", str(Z), path, "-o", png], check=True)
        return cv2.imread(png, cv2.IMREAD_UNCHANGED)[:, :, 3] > 40


def line_bands(ink, words, markers, header_lines):
    """{line: (top, bottom)} for every line of the page, and {marker key: line}."""
    text = {}
    for w in words:
        text.setdefault(w["line"], []).append((w["box"][1] + w["box"][3]) / 2)
    centre = {k: statistics.median(v) for k, v in text.items()}
    numbers = sorted(set(centre) | header_lines)
    pitch, start = np.polyfit(sorted(centre), [centre[k] for k in sorted(centre)], 1)
    of_marker = {key: min(centre, key=lambda k: abs(start + pitch * k - (b[1] + b[3]) / 2))
                 for key, b in markers.items()}
    if len(of_marker) > 3:          # markers sit at the middle of a line: a better fit
        pitch, start = np.polyfit([of_marker[k] for k in markers],
                                  [(b[1] + b[3]) / 2 for b in markers.values()], 1)
    profile = ink.sum(1)
    mid = {k: start + pitch * k for k in numbers}
    edges = [max(0.0, mid[numbers[0]] - pitch / 2)]
    for a, b in zip(numbers, numbers[1:]):
        assert b == a + 1, ("line missing", a, b)
        at = (mid[a] + mid[b]) / 2
        lo, hi = int((at - 0.28 * pitch) * Z), int((at + 0.28 * pitch) * Z)
        rows = np.flatnonzero(profile[lo:hi] == profile[lo:hi].min()) + lo
        edges.append(round(float(rows[np.abs(rows - at * Z).argmin()]) / Z, 2))
    edges.append(min(HEIGHT, mid[numbers[-1]] + pitch / 2))
    edges = [round(float(e), 2) for e in edges]
    return {k: (edges[i], edges[i + 1]) for i, k in enumerate(numbers)}, of_marker


def build_page(args):
    bundle, page = args
    words, markers, header_lines, headers = read_page(bundle, page)
    ink = render(os.path.join(bundle, "pages", "%03d.svg" % page))
    bands, marker_line = line_bands(ink, words, markers, header_lines)

    lines = {}                                  # line -> ayah -> boxes
    for w in words:
        lines.setdefault(w["line"], {}).setdefault(w["key"], []).append(w["box"])
    for key, box in markers.items():
        lines.setdefault(marker_line[key], {}).setdefault(key, []).append(box)

    extent = {n: (min(b[0] for v in a.values() for b in v), max(b[2] for v in a.values() for b in v))
              for n, a in lines.items()}
    if page > 2:                                # one column, padded by the smaller real margin
        lo = min(e[0] for e in extent.values())
        hi = max(e[1] for e in extent.values())
        pad = max(0.0, min(lo, WIDTH - hi))
        column = (max(0.0, lo - pad), min(WIDTH, hi + pad))
        extent = {n: column for n in extent}
    else:
        extent = {n: (max(0.0, e[0] - PAD_OPENING), min(WIDTH, e[1] + PAD_OPENING))
                  for n, e in extent.items()}

    rects = {}
    for number in sorted(lines):
        ayahs = lines[number]
        order = sorted(ayahs)
        left, right = extent[number]
        cursor = right
        for i, key in enumerate(order):
            stop = left
            if i + 1 < len(order):
                edge = markers[key][0]          # KeyError: an ayah that ends here has a marker
                beyond = max(b[2] for b in ayahs[order[i + 1]])
                stop = (edge + beyond) / 2 if beyond < edge else edge
            stop, cursor = round(float(stop), 2), round(float(cursor), 2)
            assert stop < cursor, (page, number, key)
            top, bottom = bands[number]
            rects.setdefault(key, []).append([stop, top, cursor, bottom])
            cursor = stop

    entries = []
    for key in sorted(rects):
        m = markers.get(key)
        entry = dict(surah=key[0], ayah=key[1], rects=rects[key], x=None, y=None)
        if m:
            entry.update(x=round((m[0] + m[2]) / 2, 2), y=round((m[1] + m[3]) / 2, 2))
        entries.append(entry)
    centres = {s: round((b[1] + b[3]) / 2, 3) for s, b in headers.items()}
    return page, entries, centres


def num(v):
    return ("%.2f" % v).rstrip("0").rstrip(".") if abs(v - round(v, 1)) > 1e-9 else "%.1f" % v


def path_data(rects):
    """One subpath per line, in the form of the shipped files."""
    return " ".join("M %s %s L %s %s L %s %s L %s %s Z"
                    % (num(a), num(t), num(b), num(t), num(b), num(u), num(a), num(u))
                    for a, t, b, u in rects)


def point_list(rects):
    """Pages 1-2: one ring of ``x,y`` points, down the right side and up the left.

    An ayah can end one line and go on at the right of the next without the two pieces
    touching. The ring then runs along the boundary and back: a join of no width."""
    right = [p for a, t, b, u in rects for p in ((b, t), (b, u))]
    left = [p for a, t, b, u in reversed(rects) for p in ((a, u), (a, t))]
    ring = []
    for p in right + left:
        if not ring or ring[-1] != p:
            ring.append(p)
    return " ".join("%.2f,%.2f" % p for p in ring)


def page_json(page, entries):
    out = []
    for e in entries:
        ids = [("surahNumber", e["surah"]), ("ayahNumber", e["ayah"])]
        if page <= 2:
            ids.reverse()
        item = dict(ids, x=e["x"], y=e["y"],
                    polygon=point_list(e["rects"]) if page <= 2 else path_data(e["rects"]))
        if e["x"] is None:
            item["continuation"] = True
        out.append(item)
    return out


def write(path, data, indent=None):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=indent,
                  separators=None if indent else (", ", ": "))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("bundle")
    ap.add_argument("out")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--names", default=os.path.join(os.path.dirname(__file__), "..",
                    "mushafs", "hafs", "kfgqpc-1441", "json", "surah.json"),
                    help="surah.json to take the surah names from")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    with Pool(args.jobs) as pool:
        pages = pool.map(build_page, [(args.bundle, p) for p in range(1, 605)], chunksize=4)

    markers, number, centres, first_page = [], {}, {}, {}
    for page, entries, headers in pages:
        write(os.path.join(args.out, "%03d.json" % page), page_json(page, entries),
              indent=4 if page <= 2 else None)
        surahs = sorted({e["surah"] for e in entries})
        if len(surahs) > 1:
            for s in surahs:
                write(os.path.join(args.out, "%03d-surah%d.json" % (page, s)),
                      page_json(page, entries), indent=4)
        for e in entries:
            if e["x"] is not None:
                number[(e["surah"], e["ayah"])] = len(number) + 1
                markers.append(dict(page=page, ayah=len(number), x=e["x"], y=e["y"]))
        centres.update(headers)
        for s in headers:
            first_page[s] = page
    write(os.path.join(args.out, "markers.json"), markers, indent=4)

    with open(args.names, encoding="utf-8") as fh:
        names = json.load(fh)
    with open(os.path.join(args.bundle, "index", "surahs.json"), encoding="utf-8") as fh:
        surahs = {s["number"]: s for s in json.load(fh)["surahs"]}
    with open(os.path.join(args.bundle, "index", "divisions.json"), encoding="utf-8") as fh:
        juz = juz_starts(json.load(fh))
    for s in names:
        n = s["number"]
        assert s["ayahCount"] == surahs[n]["ayah_count"]
        s.update(headerPosition=centres[n], pageNumber=first_page[n],
                 juzNumber=sum(1 for start in juz if start <= (n, 1)))
    write(os.path.join(args.out, "surah.json"), names, indent=4)
    print("%d pages, %d markers, %d surahs" % (len(pages), len(markers), len(names)))


def juz_starts(divisions):
    """[(surah, ayah)] where each of the 30 juz starts."""
    return [tuple(map(int, j["ayah_key"].split(":"))) for j in divisions["juz"]]


if __name__ == "__main__":
    main()
