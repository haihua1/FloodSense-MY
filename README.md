# FloodSense MY — Dataset Builder + Web App

**Product brief & feature status:** see [`FLOODSENSE.md`](./FLOODSENSE.md).

## Clone from GitHub

Install [Git LFS](https://git-lfs.com/) before cloning to download the trained models and large datasets:

```bash
git lfs install
git clone https://github.com/haihua1/FloodSense-MY.git
cd FloodSense-MY
git lfs pull
```

Local credentials, subscriber databases, environments, and backup models are excluded from this repository. Configure your own environment using `.env.example`.

## Run the included web application

The ZIP already contains the trained Random Forest model. Do not retrain it.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Windows activation command:

```powershell
.venv\Scripts\activate
```

Open `http://127.0.0.1:8000/predict` after the server reports that startup is
complete. Location-and-date prediction requires an active internet connection
because it retrieves real weather from Open-Meteo. The live dashboard also
requires access to `data.gov.my`. If that service is temporarily unavailable,
the dashboard uses its bundled official-data snapshot and clearly shows
`Degraded Mode`; press Refresh later to retrieve current readings. An upstream
failure does not mean that `output/rf_model.joblib` is missing.

To confirm that the packaged model can load:

```bash
python3 -c "import joblib; a=joblib.load('output/rf_model.joblib'); print('Random Forest model ready:', type(a.get('model', a)).__name__)"
```

---

# Flash Flood 100k Dataset Builder Pack

This pack helps you build a real training dataset for an FYP on flash-flood prediction in Malaysia.

What this pack is designed to do:
1. Download high-volume hourly weather features from Open-Meteo historical archive.
2. Read rainfall / water-level CSV exports from Public Infobanjir.
3. Merge everything into one train-ready dataset.
4. Train a baseline Random Forest model.

## Why this setup
- Open-Meteo historical archive is easy to access and can return hourly precipitation and related variables for long date ranges without requiring a paid data order.
- Public Infobanjir gives Malaysia-specific rainfall / water-level trend exports and threshold-based water-level context.
- Together, this gives you a large feature table plus Malaysia-relevant labels.

## Recommended 100k plan
### Option A: easiest to exceed 100k rows
Use 4 locations in Klang Valley from 2018-01-01 to 2025-12-31.
That gives roughly 280k hourly rows before merges and feature filtering.

### Option B: one-station official-only plan
Use Public Infobanjir Trend export at 60-minute frequency for one station over about 12 years.
That is about 105,120 rows if that station has the full history available.

## Files in this pack
- `scripts/01_download_openmeteo_hourly.py`
- `scripts/02_prepare_infobanjir_labels.py`
- `scripts/03_merge_build_features.py`
- `scripts/04_train_random_forest.py`
- `scripts/11_build_train_flood_risk.py` — validates the 2000–2010 JPS daily-event workflow, creates location-safe rainfall features, and compares time-aware models.
- `templates/recommended_locations_klang_valley.csv`
- `templates/station_map_template.csv`
- `templates/thresholds_template.csv`
- `templates/final_schema_example.csv`

## VS Code steps
### 1) Create and activate a virtual environment
Windows:
```bash
python -m venv .venv
.venv\Scripts\activate
```

macOS / Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2) Install packages
```bash
pip install pandas requests scikit-learn joblib numpy
```

### 3) Download hourly weather features
```bash
python scripts/01_download_openmeteo_hourly.py \
  --locations templates/recommended_locations_klang_valley.csv \
  --start-date 2018-01-01 \
  --end-date 2025-12-31 \
  --out output/openmeteo_hourly_klang_valley.csv
```

### 4) Export your Public Infobanjir CSV files manually
Use the official Trend page and export CSV.
Recommended export settings:
- State: your chosen state
- District: selected district
- Station: selected station
- From / To: same period you want to model
- Daily Data Type: Clean
- Cumulative Type: 60 min
- Data Frequency: 60 min
- Tab: Data
- Export: CSV

Put the exported CSV files into this folder, for example:
- `output/infobanjir_rainfall.csv`
- `output/infobanjir_waterlevel.csv`

Then fill in:
- `templates/station_map_template.csv`
- `templates/thresholds_template.csv`

### 5) Prepare Malaysia label data
```bash
python scripts/02_prepare_infobanjir_labels.py \
  --rainfall-csv output/infobanjir_rainfall.csv \
  --waterlevel-csv output/infobanjir_waterlevel.csv \
  --thresholds-csv templates/thresholds_template.csv \
  --station-map-csv templates/station_map_template.csv \
  --out output/infobanjir_labels_prepared.csv
```

### 6) Merge and build features
```bash
python scripts/03_merge_build_features.py \
  --weather-csv output/openmeteo_hourly_klang_valley.csv \
  --labels-csv output/infobanjir_labels_prepared.csv \
  --out output/final_train_dataset.csv
```

### 7) Train baseline model
```bash
python scripts/04_train_random_forest.py \
  --data-csv output/final_train_dataset.csv \
  --model-out output/rf_model.joblib \
  --metrics-out output/model_metrics.txt \
  --importance-out output/feature_importance.csv
```

## Final notes
- A bigger dataset does not automatically mean a better model. Clean labels matter more than raw row count.
- Do a time-based split, not a random split.
- Start with binary classification: `0 = no flood risk`, `1 = flood risk`.

## JPS daily flood-event workflow
The included JPS event source is labelled at state/day resolution. Run the enhanced workflow with:

```bash
python3 scripts/11_build_train_flood_risk.py
```

It reads `output/openmeteo_hourly_2000_2010_klang_valley.csv` and
`output/jps_daily_state_labels_2000_2010.csv`, then writes cleaned data,
validation details, temporal split dates, model comparison results, the selected
model, and its feature list to `output/flood_risk_workflow/`.

The target is a daily flood-event condition attached to hourly weather records;
it is not an exact hourly flood occurrence, a station-specific label, real-time
prediction, or an official warning. The workflow is for the academic prototype
only.

## Optional location detection
The prediction page can optionally use the browser's one-time location permission
to suggest the nearest supported training location. It supports Kajang, Klang,
Kuala Lumpur, and Subang Jaya only. Exact device coordinates are not sent to the
server, stored, or used as model inputs; users can always choose a location
manually. A 30 km distance warning explains when the nearest training location
may be less representative of the user's area.

## Optional daily-update subscription (Phase 2)
The prediction page includes an optional, collapsed subscription form for a future
daily update feature. It stores an email address, selected supported location,
daily delivery time, explicit consent, and an opaque unsubscribe token in the
private SQLite database `data/private/subscribers.sqlite3`. It does not send email,
create templates, or schedule jobs in this phase. Users may create one active
subscription per email/location pair and may intentionally subscribe to multiple
supported locations. The local management controls work only in the same browser
through an HttpOnly opaque cookie; this is an academic-prototype limitation.

## Daily delivery process (Phase 3)
Phase 3 adds an independent SMTP process; it does not run inside the browser dashboard.
Configure SMTP variables using `.env.example` as a reference, export them in the
scheduler environment, then run:

```bash
python3 scripts/send_daily_updates.py --dry-run
python3 scripts/send_daily_updates.py --test-email test@example.com --location "Kuala Lumpur"
python3 scripts/send_daily_updates.py
```

Dry-run previews are written to `output/email_previews/` and do not send email or
change delivery records. The production command sends only active, consented
subscribers whose `Asia/Kuala_Lumpur` preferred time falls within the script's
15-minute delivery window. SQLite keeps one delivery ledger row per subscriber and
scheduled local date, so a successful send is not repeated. Retryable failures are
limited to three attempts for clearly pre-connection temporary failures. SMTP timeouts or disconnections are treated as delivery-uncertain and are not retried automatically, avoiding possible duplicate emails.

For a local deployment, run the command every 15 minutes from cron, for example:

```cron
*/15 * * * * cd /path/to/flood_100k_builder_pack && /path/to/python scripts/send_daily_updates.py
```

Set the scheduler environment variables securely and keep the working directory
correct. Hosted GitHub Actions schedules are not exact and local SQLite is not
durable shared storage for cloud scheduling; use persistent infrastructure before
considering a production-like deployment. Never commit `data/private/subscribers.sqlite3`.
