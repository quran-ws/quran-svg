#!/usr/bin/env python3
"""Build the archives of a release from a commit, into dist/release/.

    python3 scripts/package.py v3.0.0              # from HEAD
    python3 scripts/package.py v3.0.0 --only hafs-kfgqpc-1405

Three archives for each mushaf, each with its .sha256: <mushaf>-svg.zip, <mushaf>-svg-br.zip and
<mushaf>-json.zip. Every archive says which mushaf and which version it holds: mushaf.json for
programs and ABOUT.txt for people. The pages are read from git, so an archive holds what is
committed and nothing else, and a page stamped with the name of another mushaf stops the build. The same commit gives the same bytes.
"""
import argparse, hashlib, json, re, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist" / "release"
STAMP = re.compile(rb"<dc:identifier>([^<]*)")


def git(*args, stdin=None):
    return subprocess.run(["git", *args], cwd=ROOT, input=stdin, check=True, capture_output=True).stdout


def read(paths):
    """The committed bytes of each path, in order."""
    out = git("cat-file", "--batch", stdin="".join(f"HEAD:{p}\n" for p in paths).encode())
    at = 0
    for p in paths:
        end = out.index(b"\n", at)
        size = int(out[at:end].split()[2])
        yield p, out[end + 1:end + 1 + size]
        at = end + 2 + size


def about(mushaf, archive):
    return (f"{mushaf['name_en']}\n{mushaf['name_ar']}\n\n"
            f"Author of this digital edition: Quran.ws (https://quran.ws)\n"
            f"Publisher of the mushaf: {mushaf['publisher_name_en']}\n"
            f"Calligraphy: {mushaf['calligrapher']}\n"
            f"Source: {mushaf['source']}\n"
            f"Pages: {mushaf['page_count']}. Ayahs: {mushaf['ayah_count']}.\n"
            f"File: {archive}\n"
            f"Identifier: quran.ws:{archive[:-4]}:{mushaf['version']}\n\n"
            "This file is part of an edition by Quran.ws. The newest version is at https://quran.ws\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("version")
    ap.add_argument("--only")
    args = ap.parse_args()
    if not re.fullmatch(r"v\d+\.\d+\.\d+", args.version):
        sys.exit(f"{args.version!r} is not a version such as v3.0.0")
    files = git("ls-tree", "-r", "--name-only", "HEAD", "mushafs").decode().split("\n")
    OUT.mkdir(parents=True, exist_ok=True)
    for record in sorted(f for f in files if f.endswith("/mushaf.json")):
        home = record[:-len("mushaf.json")]
        mushaf = json.loads(next(read([record]))[1])
        if home != "mushafs/{}/{}/".format(*mushaf["id"].split("-", 1)):
            sys.exit(f"{record} names {mushaf['id']}")
        if args.only and args.only != mushaf["id"]:
            continue
        mushaf["version"] = args.version
        for kind in ("svg", "svg-br", "json"):
            pages = sorted(f for f in files if f.startswith(f"{home}{kind}/"))
            main_pages = [p for p in pages if re.fullmatch(r"\d{3}\.\S+", p.rsplit("/", 1)[1])]
            if len(main_pages) != mushaf["page_count"]:
                sys.exit(f"{home}{kind}: {len(main_pages)} pages, not {mushaf['page_count']}")
            name = f"{mushaf['id']}-{kind}.zip"
            with zipfile.ZipFile(OUT / name, "w") as z:
                def add(path, data, method=zipfile.ZIP_DEFLATED):
                    info = zipfile.ZipInfo(path, (1980, 1, 1, 0, 0, 0))
                    info.compress_type, info.external_attr = method, 0o644 << 16
                    z.writestr(info, data)
                add("ABOUT.txt", about(mushaf, name))
                add("mushaf.json", json.dumps(mushaf, ensure_ascii=False, indent=2) + "\n")
                for i in range(0, len(pages), 100):
                    for path, data in read(pages[i:i + 100]):
                        if kind == "svg" and (stamp := STAMP.search(data)) \
                                and not stamp[1].startswith(f"quran.ws:{mushaf['id']}-svg:v".encode()):
                            sys.exit(f"{path} is stamped {stamp[1].decode()}, not {mushaf['id']}")
                        short = path[len(home):] if kind != "json" else path.rsplit("/", 1)[1]
                        add(short, data, zipfile.ZIP_STORED if kind == "svg-br" else zipfile.ZIP_DEFLATED)
            digest = hashlib.sha256((OUT / name).read_bytes()).hexdigest()
            (OUT / f"{name}.sha256").write_text(f"{digest}  {name}\n")
            print(f"{name}  {len(pages)} files, {(OUT / name).stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
