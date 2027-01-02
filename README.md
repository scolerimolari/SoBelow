# SoBelow · DEEP TIME

SoBelow is one integrated, mobile-first research workspace investigating the Giza Plateau, its archaeological and geological evidence, relevant physical and chemical mechanisms, and testable reconstructions of proposed ancient processes.

## One investigation, not two separate environments

The former distinction between “Deep Time” and “Drumm Models” is retired as a navigation and product boundary. All relevant research now belongs to one connected investigation. Geoffrey Drumm's proposals remain explicitly attributed hypotheses within that investigation; they are not promoted to established history.

The landing page at [index.html](./index.html) provides the unified research journey:

1. Explore the landscape.
2. Examine the evidence.
3. Investigate physical mechanisms.
4. Follow chemical processes.
5. Connect the proposed industrial network.
6. Test engineering requirements.
7. Challenge and attempt to falsify the proposals.

The original interactive landscape workspace is preserved at [explore.html](./explore.html). Its maps, survey geometry, evidence controls, spatial audits and Sphinx research remain intact.

## Evidence standard

Every area must distinguish:

- **Documented observation:** published measurements, excavated structures, original records and verified observations.
- **Established science:** accepted physical, chemical and geological principles.
- **Drumm proposal:** an interpretation attributed to Geoffrey Drumm.
- **Modelled scenario:** calculations, simulations and reconstructed engineering arrangements.
- **Unresolved:** missing, conflicting or insufficient evidence.

A successful calculation does not demonstrate that an ancient process occurred. Proposed site functions, plant equipment, chemical production and inter-site transfers remain hypotheses unless independently supported by archaeological evidence.

## Research areas and existing tools

- **Landscape:** interactive Giza explorer, survey atlas and GIZA–04 archive.
- **Evidence:** material provenance, residue register, archaeological tests and source recovery.
- **Mechanisms:** geology, physics, atmosphere and water.
- **Processes:** whole-complex process flow, coupled dependencies and Saqqara feedstock audit.
- **Industrial network:** production simulator and regional logistics.
- **Engineering:** shared process and logistics engine, mass/energy, transport/energy, water and integrated stress testing. The shared engine applies one calculation core to scaled reaction balances, feedstock totals, minimum loaded trips and illustrative tonne-kilometre energy screens; it remains a scenario tool, not evidence of ancient operation.
- **Challenge:** archaeological predictions, competing explanations and failure criteria.

The machine-readable navigation register is [data/research-navigation.json](./data/research-navigation.json). It records the common section structure and evidence classifications. The shared calculation core is [assets/deep-time-engine.js](./assets/deep-time-engine.js), with an interactive workspace at [deep-time-process-engine.html](./deep-time-process-engine.html).

## Spatial reconstruction limits

- ARCE Sphinx local origin: E500/N3000, described relative to the Sphinx south forepaw and temple axis.
- Orientation: magnetic north as read on 20 February 1978; not modern grid north.
- Horizontal registration: the historical correspondence with the GPMP model is documented, but the numeric transformation and independent checkpoint residuals have not been recovered. No reproducible transform is claimed.
- Vertical tie: +9.331 m is an approximate published conversion.
- Historical water observations are retained as individual observations; no interpolation or unsupported georeferencing is applied.
- Original geological drawings and temple drawings retain their source and recovery status. Redrawn diagrams are not original Drumm presentation materials.
- Modern geophysical acquisition paths remain in their source UTM framework and retain their quality limitations.

## Running and validation

The site is static HTML, CSS and JavaScript, deployed through GitHub Pages and designed for phone browsers. No account or local installation is required.

GitHub Actions runs `scripts/validate_site.py` before deployment. It checks duplicate IDs, fragment links, local targets, external-link safety, inline JavaScript syntax, required workspace features, dataset catalogue integrity, survey geometry and specialist research guardrails. Static validation does not replace real-device interaction testing or independent scientific review.

## Key sources

- AERA, [Giza Plateau Mapping Project](https://aeraweb.org/projects/gpmp/) and [Archaeological GIS](https://aeraweb.org/gis/).
- Glen Dash Foundation, [Giza survey downloads and control points](https://www.dashfoundation.org/Surveys-at-Giza.htm).
- Harvard University, [Digital Giza archive](https://giza.fas.harvard.edu/).
- AERA / Open Context, [ARCE Sphinx Project 1979–1983 archive](https://opencontext.org/projects/141e814a-ba2d-4560-879f-80f1afb019e9).
- Sharafeldin et al. (2019), [Shallow geophysical techniques at Giza](https://gi.copernicus.org/articles/8/29/2019/).
- Odler et al. (2021), [Arsenical copper tools of Old Kingdom Giza craftsmen](https://www.sciencedirect.com/science/article/abs/pii/S2352409X21000808).
- Serotta (2023), [Reading Tool Marks on Egyptian Stone Sculpture](https://rivista.museoegizio.it/article/reading-tool-marks-on-egyptian-stone-sculpture/).

## Research rule

Keep **observation**, **interpretation** and **hypothesis** separate. Seek evidence that could disprove a proposed mechanism as seriously as evidence that might support it. Report uncertainty, alternative explanations and null results.
