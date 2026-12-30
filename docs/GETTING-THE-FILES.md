# Getting the files without cloning 5 GB

The artwork is the bulk of this repository, and most consumers want one muṣḥaf,
or one page. Three ways, cheapest first. Only the third needs `git` at all.

## One page

```sh
curl -O https://raw.githubusercontent.com/quran-ws/quran-svg/main/mushafs/hafs/kfgqpc-1441/svg/001.svg
```

The path is `mushafs/<riwayah>/<print>/svg/<page>.svg`, zero-padded to three
digits. `svg-br/` beside it holds the same pages Brotli-compressed — 72 MB
against 414 MB for Ḥafṣ — and `json/` holds the ayah polygon layer, which is
what [`FORMAT.md`](FORMAT.md) describes.

Pin a commit rather than `main` if you need the bytes to stay put. Releases
also carry per-muṣḥaf archives — `<riwayah>-<print>-svg.zip` and
`<riwayah>-<print>-svg-br.zip` — so a release tag is a pin too, and the cheapest
way to take one muṣḥaf whole without `git`.

## One muṣḥaf

**Do not plain-`git clone` for this.** The pack is 5.29 GiB, and nearly all of it
is artwork for muṣḥafs you did not ask for:

```sh
$ git count-objects -vH
size-pack: 5.29 GiB
```

Ask for one directory instead:

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/quran-ws/quran-svg.git
cd quran-svg && git sparse-checkout set mushafs/hafs/kfgqpc-1441
```

Measured on a home connection, 2026-09-12: **7 seconds**, 684 MB on disk — 194 MB
of `.git` and 490 MB of files, of which `svg/` is 414 MB, `svg-br/` 72 MB and
`json/` 3.7 MB. `--filter=blob:none` is what does the work: file contents are
fetched only for the paths you check out, so the muṣḥafs you did not name never
arrive.

Narrow it further if you only want the compressed pages and the polygons:

```sh
git sparse-checkout set mushafs/hafs/kfgqpc-1441/svg-br mushafs/hafs/kfgqpc-1441/json
```

Add another muṣḥaf later with `git sparse-checkout add mushafs/warsh/kfgqpc-1442` — it
fetches only the new directory.

## All of it

```sh
git clone https://github.com/quran-ws/quran-svg.git
```

5.29 GiB, plus the working tree on top. Worth it to work *on* this repository,
not to read from it.

## From the CDN

Releases are mirrored to `cdn.quran.ws` under versioned URLs:

```
https://cdn.quran.ws/svg/pages/v3.0.0/manifest.json
https://cdn.quran.ws/svg/pages/v3.0.0/<mushaf>/mushaf.json
https://cdn.quran.ws/svg/pages/v3.0.0/<mushaf>/001.svg
https://cdn.quran.ws/svg/pages/v3.0.0/<mushaf>/001.json
```

`manifest.json` describes each mushaf and lists each file with its size and sha256.
`https://cdn.quran.ws/svg/pages/latest.json` names the current version. A version folder is
written once and never changed, so every file is served `Cache-Control: immutable`. The CDN
compresses with zstd, brotli or gzip for each client. The GitHub release is the canonical copy.

Older versions stay on the CDN with the names they had:

| from v3.0.0 | v2.0.0 and v2.0.1 | up to v1.2.0 |
|---|---|---|
| `hafs-kfgqpc-1441` | `hafs-kfqc-1441` | `hafs-kfqc` |
| `hafs-kfgqpc-1405` | `hafs-kfqc-1405` | `hafs-1405` |
| `shubah-kfgqpc-1443` | `shubah-kfqc-1443` | `shubah-kfqc` |
| `warsh-kfgqpc-1442` | `warsh-kfqc-1442` | `warsh-kfqc` |
| `qalun-kfgqpc-1443` | `qalon-kfqc-1443` | `qalon-kfqc` |
| `duri-kfgqpc-1443` | `douri-kfqc-1443` | `douri-kfqc` |

## What is where

Every muṣḥaf has the same files under `mushafs/<riwayah>/<print>/`:

| File | What it holds |
|---|---|
| `mushaf.json` | which mushaf it is: names, riwayah, publisher, year, counts, source |
| `svg/001.svg` | a page, with one `ayahPolygon` path for each ayah |
| `svg/106-surah4.svg` | one surah of a page that holds two or more |
| `svg-br/` | the same SVG files, compressed with Brotli |
| `json/001.json` | the ayahs of the page: surah, ayah, polygon, and the centre of the ayah marker |
| `json/surah.json`, `json/markers.json` | the surahs and the ayah markers of the whole mushaf |

`<print>` is `kfgqpc-<year>`: the King Fahd Complex and the Hijri year of the
edition. The [README](../README.md#mushafs) lists them all. Their page
numbering is **not** interchangeable, and neither are their ayah numbers — an
ayah's page in one is not its page in another. See
[qiraat-ayah-map](https://github.com/quran-ws/qiraat-ayah-map).
