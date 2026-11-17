# FloodSense MY Quick Start

The trained Random Forest model is included in `output/rf_model.joblib`.

## macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m uvicorn main:app --host 127.0.0.1 --port 8000
```

## Windows

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Then open `http://127.0.0.1:8000/predict`.

## Prediction requirements

- Keep the extracted folder structure unchanged.
- Run the command from the folder containing `main.py`.
- Location-and-date prediction needs internet access to `api.open-meteo.com`.
- The live dashboard uses `api.data.gov.my` when it is available.
- The local Random Forest model does not require retraining.

If the dashboard shows `0/4` forecast locations, the external weather service
was unavailable and the bundled fallback files could not be read. Keep the
`data/public` folder, check the internet connection, and press Refresh. When
cached readings are displayed, the page clearly shows `Degraded Mode`.
