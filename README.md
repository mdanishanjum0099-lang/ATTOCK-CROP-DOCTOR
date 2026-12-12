# Attock Crop Doctor

A Flask web application that identifies leaf diseases in maize, wheat and groundnut from a photo and shows symptoms, treatment and prevention advice.

Final project for the Artificial Intelligence course, BSCS-F24B, Air University Kamra Campus.

> Predictions are estimates for first-pass screening. Confirm any diagnosis with an agricultural expert.

## Features

- Disease detection with a separate MobileNetV2 model for each crop
- Advisory center with 12 disease and healthy profiles, search and crop filters
- Farmer case reports with optional image and status tracking
- Dashboard of detections stored in SQLite
- Weather and rain guidance for Attock using Open-Meteo

## Results on test images

| Crop | Classes | Test images | Accuracy | Macro F1 |
|---|---|---|---|---|
| Maize | 4 | 632 | 93.20% | 0.91 |
| Wheat | 3 | 64 | 93.75% | 0.94 |
| Groundnut | 5 | 161 | 93.79% | 0.95 |

These come from dataset images, not field photographs.

## Run locally (Windows PowerShell)

```powershell
python -m venv .venv_tf
.\.venv_tf\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. Detection runs offline; the weather page needs internet.

## Project structure

```
app.py               Flask routes, reports, weather
ai_predictor.py      Model loading and prediction
advisory_data.py     Advisory text
database_manager.py  SQLite storage
models/              Keras models and class names
templates/, static/  Web pages, CSS, JavaScript
```

## Datasets

- [Corn or Maize Leaf Disease Dataset](https://www.kaggle.com/datasets/smaranjitghose/corn-or-maize-leaf-disease-dataset)
- [Wheat Leaf Dataset](https://www.kaggle.com/datasets/olyadgetch/wheat-leaf-dataset)
- [Groundnut Leaf Disease Full Dataset](https://www.kaggle.com/datasets/sudippramanik260401/groundnut-leaf-disease-full-dataset-compressed)

## Limitations

No field validation, uncalibrated confidence scores, no "cannot identify" result, and no login or access control. Do not deploy publicly as it is.

## Authors

- Muhammad Danish (245227): data preparation and model training
- Muhammad Ali (245165): application development and integration

Instructor: Mustajab Hussain
