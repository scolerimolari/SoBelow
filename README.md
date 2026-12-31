# SoBelow · Giza research explorer

SoBelow is a mobile-first research workspace for exploring the Giza Plateau and evaluating proposed ancient processes against archaeological, geological and geophysical evidence.

## Two separate research faces

- **Deep Time** is the evidence workspace. It maps the plateau, presents published survey geometry, compares survey paths with approximate mapped geology, and records the limits of current interpretations.
- **Drumm Models** is a separate hypothesis workspace for Geoffrey Drumm's proposed Land of Chem / Giza mechanisms. Model outputs are scenarios, not historical evidence.

The two faces inform one another, but a model result does not become evidence merely because it is physically imaginable or can be simulated.

## Current development stages

1. **Giza explorer:** interactive geographic map, monument references, survey atlas, map layers, search and fullscreen controls.
2. **Evidence observatory:** guided evidence journey, searchable evidence register, competing explanations and falsifiable prediction standards.
3. **Spatial intelligence:** the 55 published ERI, shallow seismic-refraction and GPR acquisition paths are compared with manually digitised geology and fault traces. These crossings are approximate map relationships, not subsurface discoveries.
4. **Mechanism feasibility:** electrical, hydraulic, chemical and materials hypotheses each have explicit predictions, discriminating tests, failure criteria and conventional/natural alternatives.

5. **Sphinx spatial reconstruction:** the ARCE local grid, approximate vertical datum, recovered 1981–82 water-table profile and geological drawing provenance are recorded separately. The historical profile is plotted only against explicitly dimensioned relative chainage; the Sphinx grid is not transformed into UTM until independent shared controls and checkpoints are verified.

## Current spatial reconstruction status

- ARCE Sphinx local origin: E500/N3000, described relative to the Sphinx south forepaw and temple axis.
- Orientation: magnetic north as read on 20 February 1978; do not treat this as modern grid north.
- Horizontal registration: a historical Sphinx/GPMP correspondence is documented in Lehner (1992), which describes a merged 1991 digital model. The numeric transformation, original combined model and independent checkpoint residuals have not yet been recovered, so SoBelow does not claim a reproducible transformation.
- Vertical tie: the published +9.331 m conversion is approximate. Lehner describes a local cement datum transferred by differential levelling and a sea-level tie through survey pins at Khufu's pyramid corners; source measurement uncertainty is not stated.
- Historical water profile: three labelled water-level observations have known relative chainage and are plotted as individual points. A fourth water-level observation is retained but not plotted because its cumulative chainage is unknown. No interpolation is applied.
- Geological drawing d-gen-047: the original is selected for recovery into the GitHub Pages build output; it is not committed as a binary repository file and has not yet been georeferenced, digitised or mapped. The 1992 account identifies the Sphinx geology as three principal natural-rock members (I–III).
- Modern geophysical geometry: all 55 published acquisition paths remain in their UTM framework. The existing endpoint/length quality screen holds 20 paths out of proximity analysis; the remaining 35 are provisional, not survey-grade verified.

## Evidence and uncertainty

The 2019 Giza geophysical paper reports 10 electrical resistivity imaging profiles, 26 shallow seismic-refraction profiles and 19 ground-penetrating radar profiles. Its primary focus is shallow groundwater and geotechnical hazard. The acquisition endpoints do not provide the full inversion sections or prove an engineered electrical, chemical or hydraulic system.

Geology and fault vectors in the app are manually traced from a published figure and carry positional uncertainty. Monument footprints and some visitor map pins are approximate reference geometry, not survey-grade archaeological boundaries.

Stage 4 uses established archaeological studies of Giza copper tools and Egyptian stone-working as conventional baselines. No claim of a novel process is promoted without a dated, site-specific and independently replicated diagnostic signature.

## Running and contributing

The site is static HTML, CSS and JavaScript and is deployed through GitHub Pages. It is designed for phone browsers and does not require an account or local installation.

- Main workspace: [index.html](./index.html)
- Drumm Models: [drumm-giza.html](./drumm-giza.html)
- Historical GIZA–04 archive: [giza04-archive.html](./giza04-archive.html)

A GitHub Actions workflow runs `scripts/validate_site.py` before deployment. It checks required research sections and mobile navigation, duplicate IDs, fragment links, local link targets, safe external links, inline JavaScript syntax, and the dataset catalogue's required fields, unique IDs, HTTPS source URLs and CRS policy. These are static checks; they do not replace real-device interaction testing or independent scientific review.

## Key sources

- AERA, [Giza Plateau Mapping Project](https://aeraweb.org/projects/gpmp/) and [Archaeological GIS](https://aeraweb.org/gis/).
- Glen Dash Foundation, [Giza survey downloads and control points](https://www.dashfoundation.org/Surveys-at-Giza.htm).
- Harvard University, [Digital Giza archive](https://giza.fas.harvard.edu/).
- AERA / Open Context, [ARCE Sphinx Project 1979–1983 archive](https://opencontext.org/projects/141e814a-ba2d-4560-879f-80f1afb019e9) (public data, CC BY 4.0; its local Sphinx grid is distinct from GPMP).
- Sperber et al. (2024), [Where the Water Disappears: GPR near the Sphinx](https://aeraweb.org/wp-content/uploads/2026/05/AERAgram25_1-2.pdf#page=19).
- AERA, [2024 Great Pyramid south-floor laser survey report](https://aeraweb.org/wp-content/uploads/2026/05/AERAgram25_1-2.pdf#page=3).
- Sharafeldin et al. (2019), [Shallow geophysical techniques to investigate the groundwater table at the Great Pyramids of Giza](https://gi.copernicus.org/articles/8/29/2019/).
- Odler et al. (2021), [Arsenical copper tools of Old Kingdom Giza craftsmen: First data](https://www.sciencedirect.com/science/article/abs/pii/S2352409X21000808).
- Serotta (2023), [Reading Tool Marks on Egyptian Stone Sculpture](https://rivista.museoegizio.it/article/reading-tool-marks-on-egyptian-stone-sculpture/).
- [Photogrammetric measurement of dolerite quarrying](https://www.sciencedirect.com/science/article/pii/S2212054823000292) (2023).

## Research rule

Keep **observation**, **interpretation** and **hypothesis** separate. Prefer evidence that could disprove a proposed mechanism as much as evidence that might support it. Report uncertainty, alternative explanations and null results.
