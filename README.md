# Attock Crop Doctor

A Flask web application that identifies leaf diseases in maize, wheat and groundnut from a photo and shows symptoms, treatment and prevention advice.

Final project for the Artificial Intelligence course, BSCS-F24B, Air University Kamra Campus.

> Predictions are estimates for first-pass screening. Confirm any diagnosis with an agricultural expert.

## Project links

- [Project report (PDF)](docs/report/Attock_Crop_Doctor_Report.pdf)
- [Presentation slides (PPTX)](docs/slides/Attock_Crop_Doctor_Slides.pptx)
- [Workflow diagrams](docs/diagrams/)
- [Demo screenshots](docs/screenshots/)
- [UI and repository showcase (DOCX)](docs/screenshots/Attock_Crop_Doctor_UI_Showcase.docx)
- [Watch the screen recording](screen-recording.mp4)

## Algorithm

Convolutional Neural Network (CNN) using transfer learning from MobileNetV2 (ImageNet weights, frozen base), with one model per crop.

- **Maize and wheat:** flip, rotation and zoom augmentation, then pooling, dropout 0.3 and a softmax layer.
- **Groundnut:** pooling, dropout 0.3, a 128-unit dense layer, dropout 0.2 and a softmax layer.
- **Training:** Adam (learning rate 0.001), batch size 32, 15 epochs.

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

## How to use

1. Open **Detect disease**.
2. Upload a leaf photo (JPG, PNG or WEBP, up to 5 MB).
3. Select the matching crop and press **Analyze image**.
4. Read the predicted class, confidence and advisory.

The **Advisory**, **Weather & risk**, **Case reports** and **Dashboard** pages are available from the top menu.

## Example inputs and outputs

| Input | Output |
|---|---|
| Groundnut leaf photo, crop: Groundnut | Groundnut Alternaria Leaf Spot, 99.61% confidence, Disease Detected |
| Maize leaf photo, crop: Maize | Maize Common Rust, 99.99% confidence, Disease Detected |
| Wheat leaf photo, crop: Wheat | Healthy Wheat Leaf, 98.25% confidence, Healthy |
| No image selected | "Choose a leaf image before continuing." |

![Maize result](docs/screenshots/10_result_maize.png)

## Project structure

```
app.py               Flask routes, reports, weather
ai_predictor.py      Model loading and prediction
advisory_data.py     Advisory text
database_manager.py  SQLite storage
models/              Keras models and class names
templates/, static/  Web pages, CSS, JavaScript
notebooks/           Colab training notebooks
docs/                Report, slides, diagrams, screenshots
```

## Datasets

- [Corn or Maize Leaf Disease Dataset](https://www.kaggle.com/datasets/smaranjitghose/corn-or-maize-leaf-disease-dataset)
- [Wheat Leaf Dataset](https://www.kaggle.com/datasets/olyadgetch/wheat-leaf-dataset)
- [Groundnut Leaf Disease Full Dataset](https://www.kaggle.com/datasets/sudippramanik260401/groundnut-leaf-disease-full-dataset-compressed)

To retrain, download a dataset, arrange it into `train`, `validation` and `test` folders with one subfolder per class, and run the matching notebook in `notebooks/` on Google Colab (update the dataset path in the notebook).

## Limitations

No field validation, uncalibrated confidence scores, no "cannot identify" result, and no login or access control. Do not deploy publicly as it is.

## Authors

- Muhammad Danish (245227): data preparation and model training
- Muhammad Ali (245165): application development and integration

Instructor: Mustajab Hussain
