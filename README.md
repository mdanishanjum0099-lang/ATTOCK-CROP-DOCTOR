# Attock Crop Doctor — Stage 1

A responsive Flask frontend prototype for an AI-based crop disease detection and advisory system for Attock, Pakistan.

## Run locally

From the `attock-crop-doctor` folder, create and activate a virtual environment, install Flask, and start the app:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py app.py
```

Then open <http://127.0.0.1:5000> in your browser. On Windows, if PowerShell blocks environment activation, run the install and start commands with `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.\.venv\Scripts\python.exe app.py` instead.

## Included pages

- Home
- Disease detection (local image preview and crop selection only)
- Disease advisory (static sample content)
- Weather and disease risk (demo placeholders)
- Farmer case reports (frontend-only form)
- Admin dashboard (sample values and CSS chart visualizations)

The app does not run an AI model, provide real predictions, connect to a weather service, save or submit reports, use a database, or include authentication. Google Fonts are loaded from Google Fonts when an internet connection is available; system fonts are used as fallback.
