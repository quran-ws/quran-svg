<div align="center">

<img src=".github/banner.svg" alt="Quran SVG — Pages & Assets, Stable" width="820">

**Vector Mushaf pages in SVG, with the position of every ayah mapped on the page.**

</div>

Use it when you want to display printed Mushaf pages in a website or application and make individual ayahs selectable or connect them to recitation, Tafsir, and other features.

> صفحات مصاحف جاهزة بصيغة SVG، مع إحداثيات كل آية داخل الصفحة.
>
> استخدمه عندما تريد عرض صفحة المصحف كما هي في موقع أو تطبيق، مع إمكانية تحديد الآيات وربطها بالتلاوة أو التفسير أو غيرها من وظائف التطبيق.

## Mushafs

| Mushaf | Riwayah | Print | Pages | Ayahs | Folder | Release and CDN name |
|---|---|---|---|---|---|---|
| Madinah Mushaf | Hafs from Asim | 1441H | 604 | 6,236 | [`mushafs/hafs/kfqc-1441`](mushafs/hafs/kfqc-1441) | `hafs-kfqc-1441` |
| Madinah Mushaf | Hafs from Asim | 1405H | 604 | 6,236 | [`mushafs/hafs/kfqc-1405`](mushafs/hafs/kfqc-1405) | `hafs-kfqc-1405` |
| Madinah Mushaf | Shubah from Asim | 1443H | 604 | 6,236 | [`mushafs/shubah/kfqc-1443`](mushafs/shubah/kfqc-1443) | `shubah-kfqc-1443` |
| Madinah Mushaf | Warsh from Nafi | 1442H | 604 | 6,214 | [`mushafs/warsh/kfqc-1442`](mushafs/warsh/kfqc-1442) | `warsh-kfqc-1442` |
| Madinah Mushaf | Qalun from Nafi | 1443H | 604 | 6,214 | [`mushafs/qalon/kfqc-1443`](mushafs/qalon/kfqc-1443) | `qalon-kfqc-1443` |
| Madinah Mushaf | al-Duri from Abu Amr | 1443H | 604 | 6,218 | [`mushafs/douri/kfqc-1443`](mushafs/douri/kfqc-1443) | `douri-kfqc-1443` |

A name is `<riwayah>-kfqc-<year>`: the riwayah, the King Fahd Glorious Quran Printing
Complex, and the Hijri year of the edition. Every mushaf ships the same files in the same
format, so code written for one works with the others:

| | |
|---|---|
| `svg/001.svg` | a page, with one `ayahPolygon` path for each ayah |
| `svg/106-surah4.svg` | one surah of a page that holds two or more |
| `svg-br/` | the same SVG files, compressed with Brotli |
| `json/001.json` | the ayahs of the page: surah, ayah, polygon, and the centre of the ayah marker |
| `json/surah.json`, `json/markers.json` | the surahs and the ayah markers of the whole mushaf |

Page and line breaks differ from one mushaf to another. Take the pages and the polygons from
the same folder. [Where each mushaf came from and how it was made](docs/PROVENANCE.md).

## Get the files

```sh
# one page and its ayahs, from the CDN
curl -O https://cdn.quran.ws/svg/pages/v2.0.0/hafs-kfqc-1441/001.svg
curl -O https://cdn.quran.ws/svg/pages/v2.0.0/hafs-kfqc-1441/001.json

# one whole mushaf, from the release
gh release download v2.0.0 -R quran-ws/quran-svg -p 'hafs-kfqc-1441-svg.zip' -p 'hafs-kfqc-1441-json.zip'

# one whole mushaf with git, without the full history
git clone --depth 1 --filter=blob:none --sparse https://github.com/quran-ws/quran-svg.git
cd quran-svg && git sparse-checkout set mushafs/hafs/kfqc-1441
```

## Example

Show a page and select an ayah with a click. Change `mushaf` to any name in the table.

```html
<div id="page"></div>
<style>
  #page svg { width: 100%; max-width: 480px }
  .ayahPolygon { cursor: pointer }
  .ayahPolygon.on { fill: #d6ad64; fill-opacity: .35 }
</style>
<script type="module">
  const mushaf = 'hafs-kfqc-1441', page = '003'
  const base = `https://cdn.quran.ws/svg/pages/v2.0.0/${mushaf}`
  const box = document.querySelector('#page')
  box.innerHTML = await (await fetch(`${base}/${page}.svg`)).text()
  box.addEventListener('click', (event) => {
    const ayah = event.target.closest('.ayahPolygon')
    if (!ayah) return
    box.querySelectorAll('.on').forEach((p) => p.classList.remove('on'))
    ayah.classList.add('on')
    console.log(`surah ${ayah.getAttribute('surah')}, ayah ${ayah.getAttribute('ayah')}`)
  })
</script>
```

## On the CDN

Releases are mirrored to `cdn.quran.ws` under versioned URLs:

```
https://cdn.quran.ws/svg/pages/v2.0.0/manifest.json
https://cdn.quran.ws/svg/pages/v2.0.0/<mushaf>/001.svg
https://cdn.quran.ws/svg/pages/v2.0.0/<mushaf>/001.json
```

`manifest.json` lists each file with its size and sha256.
`https://cdn.quran.ws/svg/pages/latest.json` names the current version. A version folder is
written once and never changed, so every file is served `Cache-Control: immutable`. The CDN
compresses with zstd, brotli or gzip for each client. The GitHub release is the canonical copy.

Up to v1.2.0 the names had no year: `hafs-kfqc` is now `hafs-kfqc-1441`, `hafs-1405` is now
`hafs-kfqc-1405`, and so on. The URLs of those versions still work.

## Licence

CC BY 4.0 for the metadata and the polygon layer, MIT for `tools/`. Attribution is waived for
use inside a product. The terms of the publisher are in [`NOTICE.md`](NOTICE.md).

## What is in here

| | |
|---|---|
| `mushafs/` | the artwork and the ayah polygon layer, one directory per muṣḥaf |
| `tools/` | how the polygon layer is built and audited |
| `docs/` | [how the polygon layer ships](docs/FORMAT.md) — stacking order, the two `polygon` shapes, the opening spread · [getting the files](docs/GETTING-THE-FILES.md) — what to fetch, and what not to clone · [where the artwork came from](docs/PROVENANCE.md) — the source of each muṣḥaf and how it was made |

Issues and pull requests are welcome here. Everything that is not about *changing* this repository is on the site.
