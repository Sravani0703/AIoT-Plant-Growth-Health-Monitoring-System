# AIoT Plant Growth & Health Monitoring System

B.Tech final-year project (Computer Science and Engineering, IoT specialization), Raghu Engineering College.

An IoT setup that logs environmental readings and plant images over time and extracts simple plant-growth measurements from the images with computer vision.

## What this repository contains

| File | What it does |
|---|---|
| `data_collector.py` | Polls a NodeMCU sensor page (temperature, humidity, soil moisture) and an ESP32-CAM (JPEG snapshot) once a minute, extracts image features, and appends one row to `sensor_data.csv`. |
| `plantimagefeatures.py` | OpenCV image analysis: segments green plant pixels with an HSV mask, cleans the mask with morphological open/close, and returns plant height (pixels), leaf area (pixels²) and number of leaf regions. |
| `sensor_data.csv` | The data I collected: 866 rows from 21 Feb 2026 to 22 Mar 2026. |
| `sample_images/` | 51 example frames captured by the ESP32-CAM (about every tenth frame from the later part of the run). |
| `requirements.txt` | Python dependencies. |

## Hardware

- NodeMCU (ESP8266) with temperature/humidity and soil-moisture sensors, serving readings on a local web page.
- ESP32-CAM serving JPEG snapshots (`/capture`).

## How the pipeline works

1. `data_collector.py` fetches the sensor page and parses temperature, humidity and soil moisture with `requests`, `BeautifulSoup` and regular expressions.
2. It fetches a frame from the ESP32-CAM and saves it to `captured_images/`.
3. `plantimagefeatures.analyze_plant()` computes `height_px`, `leaf_area_px2` and `num_leaf_regions` from that frame.
4. The readings and features are appended to `sensor_data.csv`.

## CSV columns

`timestamp, temperature_C, humidity_pct, soil_moisture_pct, height_px, leaf_area_px2, num_leaf_regions, image_file`

Note: the first rows were logged before the image features were added, so they have fewer columns, and the header line in the file still shows only the original five columns.

## Run it

```bash
pip install -r requirements.txt
# Set SENSOR_URL and CAMERA_URL in data_collector.py to your devices' IP addresses
python data_collector.py
```

## Limitations

- Measurements are in pixels. There is no camera calibration, so height and area are not converted to real units.
- The green mask uses fixed HSV thresholds, so lighting changes affect the result.
- The paths and device IP addresses in `data_collector.py` are specific to my setup and must be changed.

## Model training

The model training and evaluation code is not included in this repository.

## License

Code is released under the MIT License. See `LICENSE`.
