<div align="center">

<img src=".github/banner.svg" alt="Quran SVG — Pages & Assets, Stable" width="820">

**Vector Mushaf pages in SVG, with the position of every ayah mapped on the page.**

</div>

Use it when you want to display printed Mushaf pages in a website or application and make individual ayahs selectable or connect them to recitation, Tafsir, and other features.

> صفحات مصاحف جاهزة بصيغة SVG، مع إحداثيات كل آية داخل الصفحة.
>
> استخدمه عندما تريد عرض صفحة المصحف كما هي في موقع أو تطبيق، مع إمكانية تحديد الآيات وربطها بالتلاوة أو التفسير أو غيرها من وظائف التطبيق.

## Mushafs

| Madinah Mushaf | Print | Name |
|---|---|---|
| Hafs from Asim | 1441H | [`hafs-kfgqpc-1441`](mushafs/hafs/kfgqpc-1441) |
| Hafs from Asim | 1405H | [`hafs-kfgqpc-1405`](mushafs/hafs/kfgqpc-1405) |
| Shubah from Asim | 1443H | [`shubah-kfgqpc-1443`](mushafs/shubah/kfgqpc-1443) |
| Warsh from Nafi | 1442H | [`warsh-kfgqpc-1442`](mushafs/warsh/kfgqpc-1442) |
| Qalun from Nafi | 1443H | [`qalun-kfgqpc-1443`](mushafs/qalun/kfgqpc-1443) |
| al-Duri from Abu Amr | 1443H | [`duri-kfgqpc-1443`](mushafs/duri/kfgqpc-1443) |

All mushafs have 604 pages and the same files in the same format.

## Get the files

```sh
# one page and its ayah positions
curl -O https://cdn.quran.ws/svg/pages/v3.0.1/hafs-kfgqpc-1441/001.svg
curl -O https://cdn.quran.ws/svg/pages/v3.0.1/hafs-kfgqpc-1441/001.json
```

Whole mushafs are in the [releases](https://github.com/quran-ws/quran-svg/releases/latest).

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
  const mushaf = 'hafs-kfgqpc-1441', page = '003'
  const base = `https://cdn.quran.ws/svg/pages/v3.0.1/${mushaf}`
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

## More

- [Getting the files](docs/GETTING-THE-FILES.md): CDN, releases, git
- [Format](docs/FORMAT.md)
- [Where each mushaf came from and how it was made](docs/PROVENANCE.md)

## Licence

CC BY 4.0 for the metadata and the ayah positions, MIT for `tools/`. No attribution is needed
inside a product. Terms of the publisher: [`NOTICE.md`](NOTICE.md).
