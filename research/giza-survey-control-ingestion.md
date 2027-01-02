# Giza survey-control ingestion: operator notes

## What we can safely establish now
- AERA's GPMP narrative describes an 11-station closed primary traverse and assigns N=100,000 m / E=500,000 m to the calculated horizontal centre of Khufu.
- Glen Dash's public survey index identifies a GPMP control-monuments KMZ and GDFS survey files. It says Google Earth placemark balloons may include latitude, longitude, elevation and GPMP grid location.
- The GDFS 2015 supplement publishes measured GPMP-grid observations around the casing baseline. These are useful checks on parsing and geometry, but they are not automatically independent control points for transforming the GPMP grid: their geographic coordinates must be established from source survey records, not estimated pyramid corners.

## Acquisition order
1. `GPMP-Control-Monuments.kmz` — primary candidate control layer.
2. `GDFS-2015-Master-25iii17-edited-child.xlsx` and its published coordinate supplement — remapped control monuments and 84 baseline observations.
3. `GDFS-2016-23ix18.xlsx`, `GDFS-2018-12xii18.xlsx`, `GDFS-2012-for-GE-21vii18.kmz`.
4. `Petries-Stations.kmz` — historic station network; retain as a separate provenance class.
5. `Giza-Corner-Points-2v17.kmz` — derived corner estimates only; never use as primary control.

## Ingestion and QA
Run `python scripts/ingest_giza_kmz.py <file.kmz> --output data/derived/<name>.json`.
The script preserves source checksum, raw placemark descriptions and KML coordinates, and labels parsed grid pairs as candidates requiring review. It deliberately performs no transformation.

Before any transformation:
- confirm the GPMP axis order, units, orientation and grid realization from primary documentation;
- manually verify every candidate pair against the original placemark and field record;
- identify at least four well-distributed points with independently sourced geographic coordinates;
- reserve independent checkpoints not used in the fit;
- fit a 2D similarity transform first; inspect residual vectors and leave-one-out results;
- only test an affine model if there is a documented reason (not merely because it reduces residuals);
- publish RMSE, maximum residual, checkpoint errors and point exclusions;
- if independent checkpoints are unavailable, keep layers separate.

## Source links
- AERA GPMP grid narrative: https://aeraweb.org/giza-meter-by-meter/
- Glen Dash survey index: https://www.dashfoundation.org/Surveys-at-Giza.htm
- Dash & Paulson 2015 survey paper: https://journals.sagepub.com/doi/10.1177/030751331610200114
- Published coordinate supplement: https://www.dashfoundation.org/GDFS2015-coordinates-casing.pdf
- AERA overview of the 2015 survey: https://aeraweb.org/wp-content/uploads/2022/08/AERA_2015.pdf

## Current gate
No original KMZ/XLSX binaries have yet been verified in this repository. No GPMP-to-WGS84/UTM transformation is approved. A map pin or visually plausible overlay is not a substitute for control.
