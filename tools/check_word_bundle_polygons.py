#!/usr/bin/env python3
"""Check the ayah polygons of ``build_word_bundle_polygons.py`` against the word bundle.

    python3 tools/check_word_bundle_polygons.py BUNDLE_DIR JSON_DIR [--self-test]

It reads the finished JSON files, not the builder's internals, and checks that:

1. the ink centre of every word, and of every ayah marker, lies in the polygon of its own
   ayah and in no other;
2. all 6,236 ayahs are present;
3. no two ayahs overlap;
4. a line has no gap: its rectangles touch, hold all its ink, and on pages 3-604 span one
   column; the bands of two consecutive text lines touch;
5. the per-surah files and markers.json agree with the pages.

``--self-test`` plants one fault of each kind in memory and requires the check to report it.
"""
import argparse
import copy
import glob
import json
import os
import re
import sys

EPS = 0.006


def rects_of(polygon):
    """Disjoint rectangles of a rectilinear ``polygon``: path data or an ``x,y`` point list."""
    rings = polygon.split("Z") if polygon.lstrip().startswith("M") else [polygon]
    out = []
    for ring in rings:
        n = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", ring)]
        pts = list(zip(n[0::2], n[1::2]))
        if not pts:
            continue
        ys = sorted({y for _, y in pts})
        for top, bottom in zip(ys, ys[1:]):
            mid = (top + bottom) / 2
            xs = sorted(x0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])
                        if min(y0, y1) < mid < max(y0, y1) and x0 == x1)
            assert len(xs) % 2 == 0 and not any(
                x0 != x1 and y0 != y1 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])), ring
            out += [(a, top, b, bottom) for a, b in zip(xs[0::2], xs[1::2]) if b > a]
    return out


def load(bundle, folder):
    pages = {}
    for p in range(1, 605):
        with open(os.path.join(bundle, "index", "by-page", "%03d.json" % p), encoding="utf-8") as fh:
            words = [((int(s), int(a)), w["line"], w["word_key"],
                      ((w["box"][0] + w["box"][2]) / 2, (w["box"][1] + w["box"][3]) / 2), w["box"])
                     for w in json.load(fh)["words"] for s, a in [w["ayah_key"].split(":")]]
        with open(os.path.join(folder, "%03d.json" % p), encoding="utf-8") as fh:
            entries = json.load(fh)
        pages[p] = dict(words=words, entries=entries)
    with open(os.path.join(bundle, "index", "surahs.json"), encoding="utf-8") as fh:
        counts = {s["number"]: s["ayah_count"] for s in json.load(fh)["surahs"]}
    return pages, counts


def check(pages, counts):
    bad = {k: [] for k in ("word", "marker", "missing", "overlap", "gap")}
    present, marked, words_seen = set(), [], 0
    for p, page in pages.items():
        shapes = {(e["surahNumber"], e["ayahNumber"]): rects_of(e["polygon"]) for e in page["entries"]}
        present |= set(shapes)
        marked += [(e["surahNumber"], e["ayahNumber"]) for e in page["entries"] if e["x"] is not None]

        def owners(x, y):
            return [k for k, rs in shapes.items()
                    if any(a <= x <= b and t <= y <= u for a, t, b, u in rs)]

        for key, line, name, (x, y), _ in page["words"]:
            words_seen += 1
            if owners(x, y) != [key]:
                bad["word"].append("page %d word %s is in %s" % (p, name, owners(x, y)))
        for e in page["entries"]:
            key = (e["surahNumber"], e["ayahNumber"])
            if e["x"] is not None and owners(e["x"], e["y"]) != [key]:
                bad["marker"].append("page %d marker %s is in %s" % (p, key, owners(e["x"], e["y"])))

        flat = [(k, r) for k, rs in shapes.items() for r in rs]
        for i, (ka, a) in enumerate(flat):
            for kb, b in flat[i + 1:]:
                if ka != kb and min(a[2], b[2]) - max(a[0], b[0]) > EPS \
                        and min(a[3], b[3]) - max(a[1], b[1]) > EPS:
                    bad["overlap"].append("page %d %s %s" % (p, ka, kb))

        # bands: every distinct slab of the page, then the slab of each text line
        edges = sorted({v for _, r in flat for v in (r[1], r[3])})
        bands = {}
        for line in sorted({w[1] for w in page["words"]}):
            on = [w for w in page["words"] if w[1] == line]
            y = sorted(w[3][1] for w in on)[len(on) // 2]
            slab = [(t, u) for t, u in zip(edges, edges[1:]) if t <= y <= u]
            top, bottom = slab[0] if slab else (y, y)
            spans = sorted((a, b) for _, (a, t, b, u) in flat if t <= y <= u)
            if not spans or any(abs(n[0] - m[1]) > EPS for m, n in zip(spans, spans[1:])):
                bad["gap"].append("page %d line %d: %s" % (p, line, spans))
                continue
            lo, hi = spans[0][0], spans[-1][1]
            if lo > min(w[4][0] for w in on) + 0.02 or hi < max(w[4][2] for w in on) - 0.02:
                bad["gap"].append("page %d line %d: ink outside the band" % (p, line))
            bands[line] = (top, bottom, lo, hi)
        for line, band in bands.items():
            if line + 1 in bands and abs(bands[line + 1][0] - band[1]) > EPS:
                bad["gap"].append("page %d between lines %d and %d" % (p, line, line + 1))
        if p > 2 and len({(round(b[2], 2), round(b[3], 2)) for b in bands.values()}) != 1:
            bad["gap"].append("page %d: the lines do not span one column" % p)

    every = {(s, a) for s, n in counts.items() for a in range(1, n + 1)}
    bad["missing"] = sorted(every - present) + sorted(present - every)
    bad["missing"] += sorted(every - set(marked))
    if len(marked) != len(set(marked)):
        bad["missing"].append("an ayah has two markers")
    return bad, words_seen, len(present)


def check_files(pages, folder):
    bad = []
    want = set()
    for p, page in pages.items():
        surahs = {e["surahNumber"] for e in page["entries"]}
        for s in surahs if len(surahs) > 1 else []:
            want.add("%03d-surah%d.json" % (p, s))
    have = {os.path.basename(f) for f in glob.glob(os.path.join(folder, "*-surah*.json"))}
    if want != have:
        bad.append("per-surah files differ: %s" % sorted(want ^ have))
    for name in want & have:
        with open(os.path.join(folder, name), encoding="utf-8") as fh:
            if json.load(fh) != pages[int(name[:3])]["entries"]:
                bad.append(name + " differs from its page")
    with open(os.path.join(folder, "markers.json"), encoding="utf-8") as fh:
        markers = json.load(fh)
    mine = [(p, e["x"], e["y"]) for p, page in pages.items() for e in page["entries"] if e["x"] is not None]
    if [(m["page"], m["x"], m["y"]) for m in markers] != mine \
            or [m["ayah"] for m in markers] != list(range(1, 6237)):
        bad.append("markers.json does not match the pages")
    return bad, len(want)


def self_test(pages, counts):
    """Plant a fault on a copy of page 77 and require the matching report."""
    def edit(fault):
        trial = dict(pages)
        page = trial[77] = copy.deepcopy(pages[77])
        entry = page["entries"][1]
        if fault == "border moved over a word":
            key = (entry["surahNumber"], entry["ayahNumber"])
            word = next(w for w in page["words"] if w[0] == key)
            page["words"] = [(w[0] if w is not word else (w[0][0], w[0][1] + 1),) + w[1:]
                             for w in page["words"]]
        elif fault == "one ayah removed":
            del page["entries"][1]
        else:
            rects = rects_of(entry["polygon"])
            a, t, b, u = rects[0]
            rects[0] = (a, t, b - 3, u) if fault == "gap inside a line" else (a, t, b + 3, u)
            entry["polygon"] = " ".join("M %g %g L %g %g L %g %g L %g %g Z"
                                        % (a, t, b, t, b, u, a, u) for a, t, b, u in rects)
        return trial

    ok = True
    for fault, kind in (("border moved over a word", "word"), ("one ayah removed", "missing"),
                        ("gap inside a line", "gap"), ("two ayahs overlap", "overlap")):
        bad = check(edit(fault), counts)[0]
        found = {k: len(v) for k, v in bad.items() if v}
        print("planted: %-26s %s %s" % (fault, "found" if bad[kind] else "NOT FOUND", found))
        ok &= bool(bad[kind])
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("bundle")
    ap.add_argument("folder")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    pages, counts = load(args.bundle, args.folder)
    bad, words, ayahs = check(pages, counts)
    files, variants = check_files(pages, args.folder)
    print("604 pages, %d words, %d ayahs, %d per-surah files" % (words, ayahs, variants))
    for kind, found in list(bad.items()) + [("files", files)]:
        print("%-8s %d" % (kind, len(found)), *found[:5], sep="\n  " if found else " ")
    ok = not files and not any(bad.values())
    if args.self_test:
        ok &= self_test(pages, counts)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
