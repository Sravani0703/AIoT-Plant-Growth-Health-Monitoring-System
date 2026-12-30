import plantimagefeatures
"""
IoT Data Collector
- Fetches sensor data (temperature, humidity, soil moisture) from NodeMCU
- Fetches camera frames from ESP32-CAM
- Logs sensor data to CSV
- Saves images to a folder
"""

import requests
import csv
import os
import time
import re
from datetime import datetime
from bs4 import BeautifulSoup

# ─── Configuration ────────────────────────────────────────────────────────────
SENSOR_URL   = "http://192.168.137.242" # ESP-E524CA
CAMERA_URL   = "http://192.168.137.87"

FETCH_INTERVAL_SECONDS = 60     # How often to poll (seconds)

CSV_FILE    = "sensor_data.csv"       
IMAGES_DIR  = "captured_images"
# ─────────────────────────────────────────────────────────────────────────────


def setup():
    """Create output directories and CSV header if needed."""
    os.makedirs(IMAGES_DIR, exist_ok=True)


    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["timestamp", "temperature_C", "humidity_pct", "soil_moisture_pct", "image_file"])
        print(f"[INFO] Created CSV: {CSV_FILE}")


def fetch_sensor_data():
    """
    Fetch and parse sensor HTML page.
    Returns dict with temperature, humidity, soil_moisture or None on failure.
    """
    try:
        resp = requests.get(SENSOR_URL, timeout=5)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")
        text = soup.get_text()

        # Extract numbers with regex
        temp  = re.search(r"Temperature[:\s]+([\d.]+)", text)
        hum   = re.search(r"Humidity[:\s]+([\d.]+)", text)
        soil  = re.search(r"Soil Moisture[:\s]+([\d.]+)", text)

        return {
            "temperature":    float(temp.group(1))  if temp  else None,
            "humidity":       float(hum.group(1))   if hum   else None,
            "soil_moisture":  float(soil.group(1))  if soil  else None,
        }

    except Exception as e:
        print(f"[ERROR] Sensor fetch failed: {e}")
        return None


def fetch_camera_frame(timestamp_str):
    """
    Fetch a JPEG frame from the ESP32-CAM stream/snapshot.
    Tries common snapshot endpoints, falls back to root URL.
    Returns saved filename or None.
    """
    # Common ESP32-CAM snapshot endpoints (tries in order)
    endpoints = ["/capture", "/snapshot", "/jpg", "/"]

    for endpoint in endpoints:
        url = CAMERA_URL.rstrip("/") + endpoint
        try:
            resp = requests.get(url, timeout=5, stream=True)
            content_type = resp.headers.get("Content-Type", "")

            if "image" in content_type and resp.status_code == 200:
                filename = os.path.join(IMAGES_DIR, f"frame_{timestamp_str}.jpg")
                with open(filename, "wb") as f:
                    f.write(resp.content)
                print(f"[INFO] Image saved: {filename}")
                return filename

        except Exception as e:
            print(f"[WARN] Camera endpoint {url} failed: {e}")
            continue

    print("[ERROR] Could not fetch camera frame from any endpoint.")
    return None


def log_to_csv(timestamp, sensor_data, image_file,features):
    """Append a row to the CSV file."""
    with open(CSV_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        if sensor_data:
            writer.writerow([
                timestamp,
                sensor_data.get("temperature"),
                sensor_data.get("humidity"),
                sensor_data.get("soil_moisture"),
                features['height_px'],
                features['leaf_area_px2'],
                features['num_leaf_regions'],
                image_file or ""
            ])
        else:
            writer.writerow([timestamp, "", "", "", image_file or ""])


def main():
    setup()
    print(f"[INFO] Starting data collection every {FETCH_INTERVAL_SECONDS}s")
    print(f"[INFO] Sensor URL : {SENSOR_URL}")
    print(f"[INFO] Camera URL : {CAMERA_URL}")
    print("[INFO] Press Ctrl+C to stop.\n")

    while True:
        now = datetime.now()
        timestamp     = now.strftime("%Y-%m-%d %H:%M:%S")
        timestamp_fs  = now.strftime("%Y%m%d_%H%M%S")   # safe for filenames

        print(f"[{timestamp}] Fetching data...")

        sensor_data  = fetch_sensor_data()
        image_file   = fetch_camera_frame(timestamp_fs)

        features=plantimagefeatures.analyze_plant(
            r"C:\Users\vlsra\OneDrive\Documents\plantpro\plantpro/"+image_file)
        '''
        "image_path"     : image_path,
        "image_size"     : (w, h),
        "height_px"      : height_px,
        "height_cm"      : height_cm,
        "leaf_area_px2"  : total_area_px,
        "leaf_area_cm2"  : area_cm2,
        "num_leaf_regions": len(contour_areas),
        "leaf_region_areas": contour_areas
        '''
        if sensor_data:
            print(f"  Temp={sensor_data['temperature']}°C  "
                  f"Humidity={sensor_data['humidity']}%  "
                  f"Soil={sensor_data['soil_moisture']}%" 
                  f"Height={features['height_px']} "
                  f"leaf_area_cm2={features['leaf_area_px2']} "
                  f"leaf regions={features['num_leaf_regions']} ")
        else:
            print("  Sensor data unavailable.")

        log_to_csv(timestamp, sensor_data, image_file, features)
        print(f"  Logged to {CSV_FILE}\n")

        time.sleep(FETCH_INTERVAL_SECONDS)
        # break


if __name__ == "__main__":
    main()
