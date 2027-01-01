# Where each muṣḥaf came from, and how it was made

| edition | source | made by |
|---|---|---|
| `hafs/kfgqpc-1441` | the Complex's Illustrator files, 1441H | [conversion](#from-the-complexs-files) |
| `hafs/kfgqpc-1405` | a paper copy, scanned for this project | [tracing](#from-a-printed-copy) |
| `warsh/kfgqpc-1442` | the Complex's Illustrator files, 1442H | [conversion](#from-the-complexs-files) |
| `qalun/kfgqpc-1443` | the Complex's Illustrator files, 1443H | [conversion](#from-the-complexs-files) |
| `duri/kfgqpc-1443` | the Complex's Illustrator files, 1443H | [conversion](#from-the-complexs-files) |
| `shubah/kfgqpc-1443` | the Complex's Illustrator files, 1443H | [conversion](#from-the-complexs-files) |

"The Complex" is the King Fahd Glorious Qur'an Printing Complex in Madinah.

The `dc:identifier` inside a page of `hafs/kfgqpc-1405` names the mushaf and the release in which
that page last changed. The pages of the other mushafs have no such record; `mushaf.json` beside
them names the mushaf.

## From the Complex's files

The Complex published these editions as Adobe Illustrator bundles under the name
*المصحف الرقمي — الملفات المصدرية* (Digital Mushaf master files). Each bundle holds exactly
604 `.ai` files, one per page. The shapes of the letters are the Complex's own. For each page:

1. the decorative frame, the running header and the printed page number are dropped;
2. the page is cropped to the text block;
3. the ayah markers are redrawn;
4. the ayah polygons are computed from the ayah markers and the printed lines
   ([`tools/README.md`](../tools/README.md)).

| edition here | source archive | size | SHA-256 |
|---|---|---|---|
| `mushafs/hafs/kfgqpc-1441` | `1441-AI-hafs.zip` — 1441H, Ḥafṣ | 466,430,736 B (444.82 MB) | `280c5d71ca16aaeeb3a343be1b92c76fa6df71d0671e202c026fde12402d9eef` |
| `mushafs/warsh/kfgqpc-1442` | `1442-ai-warsh.zip` — 1442H, Warsh | 417,437,136 B (398.10 MB) | `2a0c65131dac5a922502fb4740034fb4ffc57792a0b6e5c1cc34c5a3339dd5d7` |
| `mushafs/qalun/kfgqpc-1443` | `1443-qalon.zip` — 1443H, Qālūn | 551,792,593 B (526.23 MB) | `08ebd0b0ecbc5822da1eaa13a77e93a920383ee652a3b72bec09ec59de35f2da` |
| `mushafs/shubah/kfgqpc-1443` | `1443-shubah.zip` — 1443H, Shuʿbah | 543,538,523 B (518.36 MB) | `a788777b56a1784ab8aecd042fc0149e4e96a019450a24f586a4552d0d2dd426` |
| `mushafs/duri/kfgqpc-1443` | `Douri-1443.zip` — 1443H, al-Dūrī | 482,791,633 B (460.43 MB) | `f43a49555fd8c63774725e670a16c002a6024e40ad5601c8adc72846ca581c85` |

The al-Dūrī bundle carries `Last-Modified: Tue, 08 Feb 2022 10:35:43 GMT` on the KFGQPC
server and its pages are named `Douri-1443/001___douri__DM.ai` … `604___douri__DM.ai`.

### How to get the bundles

The original download host answers **from inside Saudi Arabia only**:

```
https://dm.qurancomplex.gov.sa/Download/Douri-1443.zip
```

From anywhere else that request hangs rather than failing, which reads like a dead
link and is not one. Four of the five bundles have since been removed from
`dm.qurancomplex.gov.sa` altogether. Use the mirror, which is the practical access
route and is byte-identical to the original — check it against the SHA-256 above:

```sh
curl -O https://cdn.quran.ws/KFGQPC/resources/dm/douri-1443/Douri-1443.zip
shasum -a 256 Douri-1443.zip
```

The mirror, its metadata and the digests for every KFGQPC resource live in
[quran-ws/kfgqpc-resources](https://github.com/quran-ws/kfgqpc-resources)
([browse](https://quran-ws.github.io/kfgqpc-resources/)). The al-Dūrī copy there was
recovered from the Wayback Machine after KFGQPC removed the file.

### What was checked

For al-Dūrī, pages 50 and 300 were extracted from `Douri-1443.zip`, rendered, and
compared against `mushafs/duri/kfgqpc-1443/svg/050.svg` and `300.svg`: same text, same
words, same line breaks, same fifteen lines, same page numbering. The shipped SVG is
not a pixel copy of the `.ai` page — the decorative frame, the running header and the
printed page number are dropped, the page is re-cropped to the text block, and the
ayah markers are redrawn — but the type itself is the same artwork.

For the other four, only structure was checked: 604 `.ai` pages each, named for the
matching riwāyah. Nobody has run a geometry diff on them.

## From a printed copy

`hafs/kfgqpc-1405` is the Madinah mushaf in the writing of the 1405H edition. It is not
among the page files in the bundles above, so Quran.ws traced it:

1. a paper copy printed by the Complex in 1414H was scanned for this project;
2. the outlines of the letters and marks were traced from the scan as curves, and faults of
   the print, such as ink spread, broken edges and filled openings, were repaired; 2.0.1 repairs
   996 more signs that ink had filled, such as hamzahs, shaddahs and dots, each drawn after a
   sound sign of the same print;
3. each word was tied to its text in [quran-text](https://github.com/quran-ws/quran-text), and
   the letters and signs on the page were checked against that text;
4. the ayah markers were redrawn, and the page frame and the frames around surah names were
   dropped, as in the other editions;
5. in the basmalah of 110 surahs, the end of the ra of ٱلرَّحْمَٰنِ is the one printed in
   surah 4;
6. the ayah polygons were computed from the word bundle of
   [quran-svg-elements](https://github.com/quran-ws/quran-svg-elements).

The outlines are not the Complex's files, and the Complex did not make or review them.

The polygons are built, checked and written into the pages with:

```sh
python3 tools/build_word_bundle_polygons.py <unpacked word bundle> mushafs/hafs/kfgqpc-1405/json
python3 tools/check_word_bundle_polygons.py <unpacked word bundle> mushafs/hafs/kfgqpc-1405/json --self-test
python3 tools/pages_from_polygons.py <pages> mushafs/hafs/kfgqpc-1405/json <out> --prefix quran.ws:hafs-kfgqpc-1405-svg:v3.0.0:
```

In v3.0.1 three things were redrawn to agree with the print, on the pages of v3.0.0:

- the ayah markers of pages 3 to 604 have one of the two sizes of the print, and 3,698 of them move
  to its place, 4 of them only as far as there is room. 138 whose place could not be settled stay where they were;
- the names of surahs 3 to 114 have the size and place of the print. The names on pages 1 and 2
  keep theirs, so the names come in two sizes, as in the print;
- the 1,257 small waws have new outlines.

The ayah polygons are those of v3.0.0.

## The āyah count of the 1443H Dūrī

`mushafs/duri/kfgqpc-1443/json/markers.json` has **6218** entries, and that is the count on
the pages of the 1443H printing. `quran-text` publishes the same count for this printing as
`duri-kfgqpc-1443`. Its riwāyah file, `data/mushaf/duri.json`, has **6217**, because the
Complex's text package follows the 1436H printing. The two printings differ at one place:
the 1443H printing ends an āyah after «نذير» in al-Mulk 67:9, and the 1436H printing does not.
See [quran-text, known issues §1](https://github.com/quran-ws/quran-text/blob/main/docs/known-issues.md).
