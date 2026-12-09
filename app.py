
import json
from urllib.request import urlopen
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    redirect,
    url_for,
    send_from_directory
)

from werkzeug.utils import secure_filename
from PIL import Image

from ai_predictor import predict_disease
from advisory_data import ADVISORY_DATA

from database_manager import (
    initialize_database,
    save_detection,
    get_dashboard_data,
    save_farmer_report,
    get_farmer_reports,
    update_farmer_report_status
)


app = Flask(__name__)

initialize_database()

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

ALLOWED_CROPS = {"wheat", "maize", "groundnut"}

ALLOWED_TEHSILS = {
    "Attock",
    "Fateh Jang",
    "Hazro",
    "Hassan Abdal",
    "Jand",
    "Pindigheb"
}

REPORT_UPLOAD_FOLDER = (
    Path(__file__).resolve().parent / "uploads" / "reports"
)


# ==========================================
# SERVE FARMER REPORT IMAGES
# ==========================================

@app.route("/report-image/<path:filename>")
def report_image(filename):

    return send_from_directory(
        REPORT_UPLOAD_FOLDER,
        filename
    )


# ==========================================
# LIVE WEATHER DATA
# ==========================================

def get_attock_weather():

    weather_codes = {
        0: "Clear Sky",
        1: "Mainly Clear",
        2: "Partly Cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Depositing Rime Fog",
        51: "Light Drizzle",
        53: "Moderate Drizzle",
        55: "Dense Drizzle",
        61: "Slight Rain",
        63: "Moderate Rain",
        65: "Heavy Rain",
        71: "Slight Snow",
        73: "Moderate Snow",
        75: "Heavy Snow",
        80: "Rain Showers",
        81: "Moderate Rain Showers",
        82: "Violent Rain Showers",
        95: "Thunderstorm",
        96: "Thunderstorm with Hail",
        99: "Heavy Thunderstorm with Hail"
    }

    try:

        url = (
            "https://api.open-meteo.com/v1/forecast"
            "?latitude=33.7667"
            "&longitude=72.3598"
            "&current=temperature_2m,relative_humidity_2m,"
            "apparent_temperature,precipitation,rain,"
            "weather_code,wind_speed_10m"
            "&daily=temperature_2m_max,temperature_2m_min,"
            "precipitation_probability_max"
            "&forecast_days=3"
            "&timezone=Asia%2FKarachi"
        )

        with urlopen(url, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))

        current = data.get("current", {})
        daily = data.get("daily", {})

        forecast = []

        dates = daily.get("time", [])
        max_temps = daily.get("temperature_2m_max", [])
        min_temps = daily.get("temperature_2m_min", [])

        rain_probabilities = daily.get(
            "precipitation_probability_max", []
        )

        for index in range(len(dates)):

            forecast.append({
                "date": dates[index],
                "max_temp": max_temps[index],
                "min_temp": min_temps[index],
                "rain_probability": (
                    rain_probabilities[index]
                    if index < len(rain_probabilities)
                    else None
                )
            })

        weather_code = current.get("weather_code")

        return {
            "success": True,
            "temperature": current.get("temperature_2m"),
            "feels_like": current.get("apparent_temperature"),
            "humidity": current.get("relative_humidity_2m"),
            "wind_speed": current.get("wind_speed_10m"),
            "rainfall": current.get("precipitation"),
            "condition": weather_codes.get(
                weather_code,
                "Unknown Conditions"
            ),
            "time": current.get("time"),
            "forecast": forecast
        }

    except Exception:

        app.logger.exception("Weather API request failed")

        return {
            "success": False,
            "error": (
                "Live weather information is currently unavailable. "
                "Please try again later."
            ),
            "forecast": []
        }


# ==========================================
# CROP-SPECIFIC WEATHER ADVISORY
# ==========================================

def get_crop_weather_advisories(weather):

    advisories = []

    if not weather or not weather.get("success"):
        return advisories

    forecast = weather.get("forecast", [])

    if not forecast:
        return advisories

    valid_forecasts = [
        day for day in forecast
        if day.get("rain_probability") is not None
    ]

    if not valid_forecasts:
        return advisories

    highest_rain_day = max(
        valid_forecasts,
        key=lambda day: day["rain_probability"]
    )

    max_rain_probability = highest_rain_day["rain_probability"]

    forecast_start = forecast[0].get("date")
    forecast_end = forecast[-1].get("date")

    if max_rain_probability >= 70:

        advisories = [
            {
                "crop": "Wheat",
                "title": "Rain Preparation",
                "message": (
                    "Rain is likely in the coming days. "
                    "Check field drainage and avoid unnecessary irrigation."
                ),
                "tips": [
                    "Make sure water can drain from the field.",
                    "Avoid irrigation before expected rainfall.",
                    "Monitor wheat leaves after wet weather."
                ]
            },
            {
                "crop": "Maize",
                "title": "Waterlogging Prevention",
                "message": (
                    "Prepare maize fields for possible rainfall "
                    "and prevent water from collecting around plants."
                ),
                "tips": [
                    "Keep field drainage channels clear.",
                    "Avoid excessive irrigation.",
                    "Check plants after heavy rainfall."
                ]
            },
            {
                "crop": "Groundnut",
                "title": "Soil Moisture Monitoring",
                "message": (
                    "Rain is likely. Monitor soil moisture "
                    "and make sure excess water can drain."
                ),
                "tips": [
                    "Avoid unnecessary irrigation.",
                    "Prevent waterlogging in the field.",
                    "Monitor crop condition after rainfall."
                ]
            }
        ]

    elif max_rain_probability >= 40:

        advisories = [
            {
                "crop": "Wheat",
                "title": "Weather Monitoring",
                "message": (
                    "Some rainfall is possible. "
                    "Monitor the weather before irrigation."
                ),
                "tips": [
                    "Check soil moisture before watering.",
                    "Keep drainage channels clear.",
                    "Observe crop condition regularly."
                ]
            },
            {
                "crop": "Maize",
                "title": "Field Monitoring",
                "message": (
                    "Moderate rainfall is possible. "
                    "Keep an eye on field moisture."
                ),
                "tips": [
                    "Avoid unnecessary irrigation.",
                    "Check field drainage.",
                    "Inspect plants after rainfall."
                ]
            },
            {
                "crop": "Groundnut",
                "title": "Moisture Management",
                "message": (
                    "Monitor soil moisture because rainfall "
                    "may occur during the forecast period."
                ),
                "tips": [
                    "Check soil moisture regularly.",
                    "Avoid excess watering.",
                    "Maintain proper field drainage."
                ]
            }
        ]

    else:

        advisories = [
            {
                "crop": "Wheat",
                "title": "Irrigation Monitoring",
                "message": (
                    "Low rainfall probability is forecast. "
                    "Check soil moisture before irrigation."
                ),
                "tips": [
                    "Assess soil moisture regularly.",
                    "Irrigate according to crop requirements.",
                    "Monitor crop growth."
                ]
            },
            {
                "crop": "Maize",
                "title": "Water Management",
                "message": (
                    "Rainfall probability is low. "
                    "Monitor soil moisture and irrigation needs."
                ),
                "tips": [
                    "Check soil moisture.",
                    "Avoid water wastage.",
                    "Observe plants for water stress."
                ]
            },
            {
                "crop": "Groundnut",
                "title": "Soil Moisture Check",
                "message": (
                    "Low rainfall probability is forecast. "
                    "Monitor soil moisture in the field."
                ),
                "tips": [
                    "Check soil moisture before irrigation.",
                    "Avoid unnecessary watering.",
                    "Monitor crop condition."
                ]
            }
        ]

    for advisory in advisories:

        advisory["rain_probability"] = max_rain_probability
        advisory["rain_probability_date"] = highest_rain_day["date"]
        advisory["forecast_start"] = forecast_start
        advisory["forecast_end"] = forecast_end

    return advisories


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():
    return render_template("index.html")


# ==========================================
# DISEASE DETECTION PAGE
# ==========================================

@app.route("/detection")
def detection():
    return render_template("detection.html")


# ==========================================
# ADVISORY PAGE
# ==========================================

@app.route("/advisory")
def advisory():

    return render_template(
        "advisory.html",
        advisory_data=ADVISORY_DATA
    )


# ==========================================
# WEATHER PAGE
# ==========================================

@app.route("/weather")
def weather():

    weather_data = get_attock_weather()

    crop_advisories = get_crop_weather_advisories(
        weather_data
    )

    return render_template(
        "weather.html",
        weather=weather_data,
        crop_advisories=crop_advisories
    )


# ==========================================
# FARMER REPORTS PAGE
# ==========================================

@app.route("/reports", methods=["GET", "POST"])
def reports():

    if request.method == "POST":

        farmer_name = request.form.get(
            "farmer_name", ""
        ).strip()

        crop = request.form.get(
            "crop", ""
        ).strip().lower()

        tehsil = request.form.get(
            "tehsil", ""
        ).strip()

        disease = request.form.get(
            "disease", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        image_file = request.files.get("image")

        if len(farmer_name) > 100:
            return render_template(
                "reports.html",
                error_message="Farmer name cannot exceed 100 characters.",
                reports=get_farmer_reports()
            )

        if crop not in ALLOWED_CROPS:
            return render_template(
                "reports.html",
                error_message="Please select a valid crop.",
                reports=get_farmer_reports()
            )

        if tehsil not in ALLOWED_TEHSILS:
            return render_template(
                "reports.html",
                error_message="Please select a valid tehsil.",
                reports=get_farmer_reports()
            )

        if len(disease) > 150:
            return render_template(
                "reports.html",
                error_message="Disease or concern cannot exceed 150 characters.",
                reports=get_farmer_reports()
            )

        if not description or len(description) > 2000:
            return render_template(
                "reports.html",
                error_message="Description is required and must not exceed 2000 characters.",
                reports=get_farmer_reports()
            )

        image_filename = None
        saved_image_path = None

        try:

            if image_file and image_file.filename:

                original_filename = secure_filename(
                    image_file.filename
                )

                if (
                    not original_filename
                    or "." not in original_filename
                ):
                    return render_template(
                        "reports.html",
                        error_message="Invalid image filename.",
                        reports=get_farmer_reports()
                    )

                extension = original_filename.rsplit(".", 1)[-1].lower()

                if extension not in ALLOWED_EXTENSIONS:
                    return render_template(
                        "reports.html",
                        error_message="Only JPG, JPEG, PNG and WEBP images are allowed.",
                        reports=get_farmer_reports()
                    )

                image_data = image_file.read()

                if not image_data:
                    return render_template(
                        "reports.html",
                        error_message="The uploaded image is empty.",
                        reports=get_farmer_reports()
                    )

                try:
                    image = Image.open(BytesIO(image_data))
                    image.verify()

                except Exception:
                    return render_template(
                        "reports.html",
                        error_message="The uploaded file is not a valid image.",
                        reports=get_farmer_reports()
                    )

                image_filename = f"{uuid4().hex}.{extension}"

                REPORT_UPLOAD_FOLDER.mkdir(
                    parents=True,
                    exist_ok=True
                )

                saved_image_path = (
                    REPORT_UPLOAD_FOLDER / image_filename
                )

                saved_image_path.write_bytes(image_data)

            save_farmer_report(
                farmer_name=farmer_name or None,
                crop=crop,
                tehsil=tehsil,
                disease=disease or None,
                image_filename=image_filename,
                description=description
            )

            return redirect(
                url_for("reports", submitted="1")
            )

        except Exception:
            app.logger.exception("Farmer report submission failed")

            if saved_image_path and saved_image_path.exists():
                saved_image_path.unlink()

            return render_template(
                "reports.html",
                error_message="Unable to submit your report. Please try again.",
                reports=get_farmer_reports()
            )

    return render_template(
        "reports.html",
        reports=get_farmer_reports(),
        success_message=(
            "Your farmer report has been submitted successfully!"
            if request.args.get("submitted") == "1"
            else None
        )
    )


# ==========================================
# UPDATE FARMER REPORT STATUS
# ==========================================

@app.route("/reports/update-status/<int:report_id>", methods=["POST"])
def update_report_status(report_id):

    new_status = request.form.get("status", "").strip()

    allowed_statuses = {
        "Pending",
        "Under Review",
        "Resolved"
    }

    if new_status not in allowed_statuses:
        return redirect(url_for("reports"))

    updated = update_farmer_report_status(
        report_id,
        new_status
    )

    if not updated:
        return redirect(url_for("reports"))

    return redirect(url_for("reports", updated="1"))


# ==========================================
# DASHBOARD PAGE
# ==========================================

@app.route("/dashboard")
def dashboard():

    dashboard_data = get_dashboard_data()

    return render_template(
        "dashboard.html",
        dashboard=dashboard_data
    )


# ==========================================
# AI DISEASE PREDICTION API
# ==========================================

@app.route("/predict", methods=["POST"])
def predict():

    crop = request.form.get("crop", "").strip().lower()
    image_file = request.files.get("image")

    if not crop:
        return jsonify({
            "success": False,
            "error": "Please select a crop."
        }), 400

    if crop not in ALLOWED_CROPS:
        return jsonify({
            "success": False,
            "error": "Invalid crop selection."
        }), 400

    if image_file is None or not image_file.filename:
        return jsonify({
            "success": False,
            "error": "Please upload a leaf image."
        }), 400

    if "." not in image_file.filename:
        return jsonify({
            "success": False,
            "error": "Invalid image filename."
        }), 400

    extension = image_file.filename.rsplit(".", 1)[-1].lower()

    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({
            "success": False,
            "error": "Only JPG, JPEG, PNG and WEBP images are allowed."
        }), 400

    try:

        image_data = image_file.read()

        if not image_data:
            return jsonify({
                "success": False,
                "error": "The uploaded image is empty."
            }), 400

        result = predict_disease(
            BytesIO(image_data),
            crop
        )

        class_name = result.get("class_name", "")

        result["advisory"] = ADVISORY_DATA.get(
            class_name,
            {
                "message": "No advisory is currently available for this prediction."
            }
        )

        save_detection(
            crop=result["crop"],
            disease=result["disease"],
            confidence=result["confidence"],
            status=result["status"]
        )

        return jsonify({
            "success": True,
            "result": result
        }), 200

    except ValueError as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except FileNotFoundError:

        app.logger.exception("AI model file error")

        return jsonify({
            "success": False,
            "error": "Required AI model files are missing."
        }), 500

    except Exception:

        app.logger.exception("Prediction failed")

        return jsonify({
            "success": False,
            "error": "Something went wrong during image analysis."
        }), 500


# ==========================================
# HANDLE OVERSIZED UPLOADS
# ==========================================

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({
        "success": False,
        "error": "Image is too large. Maximum allowed size is 5 MB."
    }), 413


# ==========================================
# RUN FLASK APPLICATION
# ==========================================

if __name__ == "__main__":
    app.run(debug=True)
