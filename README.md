<div align="center">

<img src=".github/banner.svg" alt="Quran SVG — Pages & Assets, Stable" width="820">

**Vector Mushaf pages in SVG, with the position of every ayah mapped on the page.**

</div>

Use it when you want to display printed Mushaf pages in a website or application and make individual ayahs selectable or connect them to recitation, Tafsir, and other features.

> صفحات مصاحف جاهزة بصيغة SVG، مع إحداثيات كل آية داخل الصفحة.
>
> استخدمه عندما تريد عرض صفحة المصحف كما هي في موقع أو تطبيق، مع إمكانية تحديد الآيات وربطها بالتلاوة أو التفسير أو غيرها من وظائف التطبيق.

| | |
|---|---|
| **Riwayat** | 5 |
| **Mushafs** | 6 |
| **Ayah polygons** | 37,354 |
| **Licence** | CC BY 4.0 for the metadata and polygon layer, MIT for `tools/`; attribution waived for use inside a product |

```sh
# one page
curl -O https://raw.githubusercontent.com/quran-ws/quran-svg/main/mushafs/hafs/kfqc/svg/001.svg

# one whole mushaf, without the 5.29 GiB a plain `git clone` fetches
git clone --depth 1 --filter=blob:none --sparse https://github.com/quran-ws/quran-svg.git
cd quran-svg && git sparse-checkout set mushafs/hafs/kfqc
```

## On the CDN

Releases are mirrored to `cdn.quran.ws` under immutable, versioned URLs, so an
application can fetch one page over HTTPS without cloning the repository:

```
https://cdn.quran.ws/svg/pages/v1.1.1/manifest.json
https://cdn.quran.ws/svg/pages/v1.1.1/hafs-kfqc/001.svg    the artwork
https://cdn.quran.ws/svg/pages/v1.1.1/hafs-kfqc/001.json   its ayah polygons
```

Every mushaf in the release is published under its own edition folder:
`douri-kfqc`, `hafs-1405`, `hafs-kfqc`, `qalon-kfqc`, `shubah-kfqc` and
`warsh-kfqc`. A page that holds two surahs also has a per-surah file beside it,
such as `106-surah4.svg`. `hafs-1405` has the per-surah JSON files only. Only the raw `svg` set goes up, because the CDN negotiates
zstd, brotli or gzip per client.

A folder is written once and never rewritten, so every file is served
`Cache-Control: immutable`. `manifest.json` lists each file with its size and
sha256. `https://cdn.quran.ws/svg/pages/latest.json` names the current version.

The CDN mirrors the GitHub release, which remains the canonical artifact.

## hafs-1405

`hafs-1405` is the Madinah mushaf in its 1405H writing, Hafs from Asim. Quran.ws
traced it from a print scanned for this project. It has 604 pages in one weight,
Normal. It is not the Complex's own vector file.

It differs from the other five mushafs:

- the SVG pages hold no `ayahPolygon` paths. Draw the polygons from the JSON
  files, in the units of the page's `viewBox`;
- the ink is one colour. There is no page frame and no frame around a surah name.
  The ayah marker is black;
- there are no per-surah SVG files.

Its line and page breaks are not those of `hafs-kfqc`. See
[`docs/FORMAT.md`](docs/FORMAT.md#4-hafs-1405).

## What is in here

| | |
|---|---|
| `mushafs/` | the artwork and the ayah polygon layer, one directory per muṣḥaf |
| `tools/` | how the polygon layer is built and audited |
| `docs/` | [how the polygon layer ships](docs/FORMAT.md) — stacking order, the two `polygon` shapes, the opening spread · [getting the files](docs/GETTING-THE-FILES.md) — what to fetch, and what not to clone · [where the artwork came from](docs/PROVENANCE.md) — the source bundle and digest behind each muṣḥaf |

Issues and pull requests are welcome here. Everything that is not about *changing* this repository is on the site.
