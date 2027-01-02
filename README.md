# INWOOD — Forest Cover Atlas

Live atlas: https://vcolaprice1.github.io/inwood_cover/

An English-language historical forest GIS for Belluno, Dolina, Szeben and Háromszék. Compare earlier and later reconstructions, persistent forest, gain and loss; use swipe or alternating views; inspect areas in hectares and square kilometres; download CSV and complete analytical GeoJSON.

## Chronology

| Study area | Earlier reconstruction | Later reconstruction |
|---|---|---|
| Belluno | 1875–1876; substitute sheets: Pieve di Cadore 1908, Aviano 1916, Conegliano 1918 | 1914–1918 |
| Dolina, Galicia | 1876–1878 | Mainly 1914; Okormezo 1907; Porohy undated, provisionally attributed to the 1914 series |
| Szeben | 1875–1879 | 1912–1915 |
| Háromszék | 1875–1876 | 1914–1918 |

Dates and notes are maintained in `dist/data/chronology.json`. Run `python scripts/update_metadata.py` after editing it. This updates the catalogue and date labels in downloads without changing analytical geometry. The later Belluno dates apply to the second forest reconstruction already supplied to the project. The map periods are not spatially uniform; Belluno's substitute sheets overlap the later period.

## Local preview

Serve the static `dist/` directory:

```sh
python -m http.server 8766 --directory dist
```

Open http://localhost:8766. No frontend build or API key is required.

## Basemaps and boundaries

The default basemap uses OpenStreetMap/OpenMapTiles vector data hosted by OpenFreeMap, rendered through MapLibre with a custom style containing water and natural land-cover layers only. Labels, roads, buildings, settlements, POIs and administrative borders are excluded. The pale modern land cover is context, not historical forest data. Lakes can include artificial reservoirs. Standard OSM is also available.

If vector rendering or tile loading fails, the interface explicitly announces a local Natural Earth fallback (1:50 million). CARTO is not used.

Austria-Hungary's outer boundary and 18 historical Lands come from the supplied 1910 boundary dataset. They are drawn as outlines with white halos and no polygon fill. Land names follow the dataset's groupings rather than a claim of uniform administrative status. The first source feature groups the Austrian Littoral under Istrien. Study-area and municipal boundaries can be switched independently.

## Methods

The in-app Methods & sources dialog documents:

- Colour Third Military Survey maps: raster cropping, distributed training samples, dzetsaka Random Forest classification, binary forest-mask extraction, Sieve filtering, polygonisation, metric reprojection, geometry repair, minimum patch area, hole inspection/restoration, simplification, smoothing, dissolution and visual validation. Settings come from the project's QGIS guide and are not reapplied by the atlas.
- Black-and-white maps: dependent vectorisation following Bednarczyk, Kaim & Ostafin (2016).
- Overlay uncertainty and sliver polygons: Sae-Jung, Chen & Phuong (2008), especially p. 827. The atlas does not implement their error simulations or split-and-merge correction.
- Backdating/updating: Kaim et al. (2016) and Feranec et al. (2007). Choosing the closest available map sheet is separately documented as the project's source-selection rule.

Full references and DOI links are provided in the dialog. It distinguishes the source-extraction thresholds from the separate web-display simplification.

## Reproducible analytical processing

```sh
python -m pip install --target .gis-deps -r requirements.txt
python scripts/prepare_data.py "PATH/TO/GIS"
python scripts/validate_data.py
```

The input directory must contain the supplied files under unique names. The imperial shapefile requires its accompanying SHX, DBF and PRJ files. Input files are read only. The catalogue records filenames, SHA-256 fingerprints, source CRS and geometry repairs for provenance, although filenames are not discussed in the interface.

Each reconstruction is repaired, projected to EPSG:3035 and dissolved before calculating areas. Persistence is the intersection; gain is later minus earlier; loss is earlier minus later. Net change is gain minus loss. Within-period overlaps are counted once. Only Belluno is clipped to the selected administrative masks. The imperial outlines are contextual throughout. Out-of-boundary areas are reported in the methods panel.

The web map uses WGS84 geometry simplified by 5 m and omits components below 25 m² for display only. Full analytical GeoJSON downloads and statistics preserve all components without these display filters. Final WGS84 exports are repaired for numerical degeneracies introduced by reprojection. No independent survey-footprint mask was supplied; comparable coverage is assumed. Map differences are not automatically real forest changes, and annual rates are not estimated.

Belluno's study outline combines the supplied provincial boundary with Cortina d'Ampezzo, Livinallongo del Col di Lana and Colle Santa Lucia. Their separate municipal outlines refer to 1991.

Háromszék includes both supplied forest reconstructions, retained in full, with persistence, gain and loss calculated using the same workflow as the other three study areas.

## Deployment

GitHub Pages serves the root of the `gh-pages` branch. After committing changes to main:

```sh
git push origin main
git subtree split --prefix=dist -b codex/pages
git push origin codex/pages:gh-pages
```

The existing local `codex/pages` branch can be updated by the subtree command when its history is compatible. Do not force-push unrelated history. The optional Actions workflow supports a future switch to Actions-based Pages publishing. Sites configuration is stored in `.openai/hosting.json`; it does not affect GitHub Pages.

## Attribution

- Leaflet 1.9.4; MapLibre GL JS 5.6.2; MapLibre GL Leaflet 0.1.4. Vendor licences are in `dist/vendor/`.
- OpenStreetMap: https://www.openstreetmap.org/copyright
- OpenFreeMap: https://openfreemap.org/quick_start/
- OpenMapTiles: https://openmaptiles.org/
- Natural Earth fallback, public domain: https://www.naturalearthdata.com/about/terms-of-use/

Natural Earth fallback data derive from 1:50m land, lakes and rivers, clipped to Europe. Research-data rights remain with their holders; no open licence is assigned without the author's instruction. Google Fonts are optional, with system-font fallbacks.

## Forest share of the study area

The sidebar reports the total study boundary area and the percentage covered by forest in each reconstruction. Forest share = (total reconstructed forest minus forest outside the study boundary) / total study boundary area × 100. The denominator includes all land and water in the selected territory. Changes in this share are percentage points. See dist/data/forest-share.csv.

## Belluno territories and dates

Run python scripts/belluno.py GIS_ROOT after the initial data build and metadata updates, then python scripts/validate_data.py. The new script also refreshes Belluno rows in both CSV files. The original unclipped pair remains archived under its original file names. The catalogue points to clipped files for all interactive Belluno views.

- The 1881 province excludes the three Tyrolean municipalities. Their 1991 polygons take precedence in the 0.202 km² boundary overlap. The combined view unites the two disjoint masks.
- The two Second Military Survey vectors are clipped separately. Reported Lombardy–Venetia publication dates (1820–1824) and observed sheet dates (1826 and 1827) differ. Tyrolean survey dates span 1816–1820. The year buttons summarize these ranges.
- The two Third Military Survey reconstructions are split by the same masks. For CORINE 2018 the wider input also includes much of the province, so only its intersection with the three municipalities is used. The provincial source supplies the rest. Both definitions are available.
- Links such as #belluno/sms-clc/province/strict and #belluno/original/towns preserve the selected comparison. The combined and separate territories are alternative views and must never be added together.

## Second Military Survey

Run `python scripts/add_sms.py GIS_ROOT` after rebuilding the reference periods or refreshing coverage ratios, then run `python scripts/add_clc.py GIS_ROOT` and `python scripts/validate_data.py`. Dolina uses the revised, merged layer `parti_singole` in Dolina_SMS_cover.gpkg. The overlapping partial extraction is excluded. The dates 1861–1864 indicate publication. Links #dolina/early and #dolina/late compare SMS with 1876–1878 and 1914 respectively. #dolina/original retains the previous pair. These keys also identify the target dates in the SMS change rows of areas.csv.

## CORINE Land Cover 2018

Dolina uses the union of classes 311, 312, 313 and 324 in the clipped layer `ritagliato_da_maschera` of Dolina_CLC18.gpkg. This includes transitional woodland/shrub. Links #dolina/sms-clc, #dolina/early-clc and #dolina/late-clc compare 1861-1864, 1876-1878 and 1914 with 2018.

## Dolina sensitivity analysis

Run scripts/add_clc.py after scripts/add_sms.py to build both definitions. The standard link #dolina/late-clc includes class 324. Append /strict for classes 311, 312 and 313 only. Both rows appear in the time series. Full totals and change layers use the complete mapped extent. Forest shares use only the area inside the district. The scenario spread is not an uncertainty interval.

## Háromszék · Second Military Survey

Run `python scripts/add_sms.py GIS_ROOT --case haromszek`. The two sheet ranges 1853–1858 and 1869–1870 represent a single baseline. The GeoPackage has two overlapping layers in EPSG:3844 without date attributes. The county-wide layer `ritagliato_da_maschera` is used alone. The smaller layer overlaps it by approximately 1,193.70 km² out of 1,193.94 km². The links #haromszek/early and #haromszek/late compare the baseline with 1875–1876 and 1914–1918 respectively.
