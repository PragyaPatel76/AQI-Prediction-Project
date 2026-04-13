# 🌿 AQI Predictor – India CPCB Standard

A real-time, academic-level **Air Quality Index Prediction** web application built with **Streamlit**.

## 📋 Features

| Feature | Details |
|---|---|
| 🌐 Live Data | Fetches pollutant & weather data via OpenWeatherMap API |
| 🧮 CPCB AQI | Calculates AQI using India's official CPCB breakpoints |
| 🎯 Gauge Meter | Interactive animated AQI gauge with colour-coded bands |
| 📊 Charts | Sub-index bar chart, pollutant radar, 5-day forecast trend |
| ⚠️ Health Impacts | Category-specific impacts for each AQI range |
| 💊 Remedies | Practical daily-life precautions to reduce exposure |
| 👤 Age Groups | Separate risk analysis for children, adults, elderly & patients |
| 📋 AQI Criteria | Full CPCB classification & pollutant breakpoint tables |
| 📄 PDF Report | One-click downloadable PDF report for academic submission |

## 🧪 Pollutants Used

| Pollutant | Full Name | Unit |
|---|---|---|
| PM2.5 | Fine Particulate Matter | µg/m³ |
| PM10 | Coarse Particulate Matter | µg/m³ |
| NO₂ | Nitrogen Dioxide | µg/m³ |
| SO₂ | Sulphur Dioxide | µg/m³ |
| CO | Carbon Monoxide | mg/m³ |
| O₃ | Ozone | µg/m³ |
| NH₃ | Ammonia | µg/m³ |

## 🧮 AQI Calculation (CPCB Formula)

```
Sub-Index (SI) for each pollutant =
    ((IHigh - ILow) / (CHigh - CLow)) × (Cp - CLow) + ILow

Final AQI = MAX(SI_PM2.5, SI_PM10, SI_NO2, SI_SO2, SI_CO, SI_O3, SI_NH3)
```

Where:
- `Cp` = Concentration of pollutant
- `IHigh`, `ILow` = AQI range for the breakpoint
- `CHigh`, `CLow` = Concentration range for the breakpoint

## 🚀 Setup & Installation

### 1. Clone or Download the project
```bash
git clone <your-repo-url>
cd aqi_project
```

### 2. Create a virtual environment (recommended)
```bash
python -m venv venv
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Get a FREE OpenWeatherMap API Key
1. Go to [https://openweathermap.org/api](https://openweathermap.org/api)
2. Sign up for a free account
3. Navigate to **My API Keys** in your dashboard
4. Copy your API key (takes ~10 minutes to activate after signup)

### 5. Run the application
```bash
streamlit run app.py
```

The app will open at **http://localhost:8501**

## 🖥️ How to Use

1. Launch the app with `streamlit run app.py`
2. Enter your **OpenWeatherMap API key** in the left sidebar
3. Type any **Indian city name** (e.g. Delhi, Mumbai, Kolkata, Bengaluru, Hyderabad)
4. Click **Analyse →**
5. Explore all tabs: Gauge, Charts, Health Impacts, Remedies, Age Risks, Criteria
6. Download a PDF report for academic submission

## 📁 Project Structure

```
aqi_project/
│
├── app.py               ← Main Streamlit application
├── requirements.txt     ← Python dependencies
└── README.md            ← This file
```

## 🏫 Academic Context

This project demonstrates:
- **REST API Integration** (OpenWeatherMap Geocoding, Air Pollution & Forecast APIs)
- **Environmental Data Science** (CPCB AQI computation methodology)
- **Data Visualisation** (Plotly gauge, bar, radar, and time-series charts)
- **Public Health Informatics** (Age-group risk stratification)
- **Document Generation** (Automated PDF reporting with FPDF2)

## 📌 AQI Categories (CPCB)

| Range | Category | Meaning |
|---|---|---|
| 0–50 | 🟢 Good | Minimal impact |
| 51–100 | 🟡 Satisfactory | Minor discomfort to sensitive people |
| 101–200 | 🟡 Moderate | Breathing discomfort for lung/heart patients |
| 201–300 | 🟠 Poor | Discomfort to most on prolonged exposure |
| 301–400 | 🔴 Very Poor | Respiratory illness risk |
| 401–500 | 🟣 Severe | Serious health effects for all |

## ⚠️ Disclaimer

This application uses real-time data from OpenWeatherMap for **academic and informational purposes only**. Always refer to official CPCB (Central Pollution Control Board) and state pollution control board notifications for authoritative AQI data.

## 🛠️ Tech Stack

- **Frontend**: Streamlit + Custom CSS
- **Charts**: Plotly (Gauge, Bar, Radar, Line)
- **PDF**: FPDF2
- **Data**: Pandas
- **API**: OpenWeatherMap (Geocoding + Air Pollution + Forecast)
- **Language**: Python 3.9+

---
*Developed as an academic project following India CPCB AQI standards.*
