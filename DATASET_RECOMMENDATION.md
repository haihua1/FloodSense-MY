# Recommended dataset stack for a Malaysia flash-flood FYP

## Best practical stack
1. Public Infobanjir Trend export
   - Use for Malaysia-specific rainfall and water-level time series.
   - Use the water-level threshold values for labels.
   - Export in CSV using a fixed frequency (recommended: 60 min for first model).

2. Open-Meteo historical archive
   - Use for large-volume hourly weather features.
   - Good for quickly exceeding 100k rows across multiple coordinates.

3. Optional premium source: METMalaysia myMETdata
   - Use if your supervisor wants an official purchased hourly rainfall record.

## Recommended target
- Binary target for first model:
  - 0 = no flood risk
  - 1 = warning-or-danger water-level condition in next 1 hour

## Why not rely on monthly flood datasets?
Monthly flood records are too coarse for an hourly or flash-flood prediction model.
They are useful only for background validation, not as your main next-hour label.

## Recommended starting area
Klang Valley:
- Kuala Lumpur
- Subang Jaya
- Kajang
- Klang

## 100k row examples
- 1 location x hourly x 12 years = about 105,120 rows
- 4 locations x hourly x 8 years = about 280,000 rows
- 3 stations x 15-minute x 1 year = about 105,120 rows
