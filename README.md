# 🌬️ Smart Air Conditioner Using Fuzzy Logic

A Python-based intelligent AC control system that uses **Fuzzy Logic** to determine cooling level, fan speed, and comfort based on room temperature and humidity. Features a rich **Streamlit web dashboard** and a **CLI version**.

---

## ✨ Features

### Streamlit Dashboard (`app.py`)
- **Smart Summary Dashboard** — Temperature, Humidity, Heat Index (Feels Like), Comfort Level
- **AC Outputs** — Real-time Cooling Level, Fan Speed, and Comfort Level with animated gauge bars
- **3 Operating Modes** — 🌿 Eco / ⚡ Normal / 🚀 Turbo (each shifts fuzzy membership functions)
- **Energy Usage Indicator** — per mode (Low / Medium / High)
- **Quick Presets** — ☀️ Hot Day, 💦 Humid Day, 😊 Comfortable, 🥶 Cold Day
- **Human-like Explanation** — why the AC made each decision, using heat index reasoning
- **Mode Comparison Table** — see how Eco / Normal / Turbo respond to the same conditions
- **Membership Function Charts** — 6 subplots with live current-value highlighting
- **Active Fuzzy Rule Highlighting** — in the 9-rule truth table
- **Sample Test Results Table** — 8 preset scenarios across all modes

### CLI Version (`main.py`)
- Runs 7 sample test cases in a formatted table
- Accepts custom temperature, humidity, and mode input
- Prints full decision explanation in plain text

---

## 📁 Project Structure

```
Smart Air Conditioner/
│
├── app.py            ← Streamlit web dashboard (full featured)
├── fuzzy_engine.py   ← Core Fuzzy Logic engine (shared by both)
├── main.py           ← CLI interface
├── requirements.txt  ← Python dependencies
└── README.md         ← This file
```

---

## 🔢 Inputs and Output

| Variable      | Range      | Fuzzy Sets                    |
|---------------|------------|-------------------------------|
| Temperature   | 0 – 45 °C  | Low, Medium, High             |
| Humidity      | 0 – 100 %  | Low, Medium, High             |
| Cooling Level | 0 – 100 %  | Low, Medium, High             |
| Fan Speed     | 0 – 100 %  | Low, Medium, High             |
| Comfort Level | 0 – 100 %  | Poor, Fair, Good, Excellent   |

---

## 🧠 Fuzzy Rules (9 Core Rules)

| If Temp  | AND Humidity | → Cooling | → Fan  | → Comfort |
|----------|--------------|-----------|--------|-----------|
| Low      | Low          | Low       | Low    | Excellent |
| Low      | Medium       | Low       | Low    | Good      |
| Low      | High         | Medium    | Medium | Fair      |
| Medium   | Low          | Low       | Low    | Good      |
| Medium   | Medium       | Medium    | Medium | Good      |
| Medium   | High         | High      | High   | Fair      |
| High     | Low          | Medium    | Medium | Fair      |
| High     | Medium       | High      | High   | Poor      |
| High     | High         | High      | High   | Poor      |

> 3 additional edge rules enforce full-blast cooling at extreme heat, minimal fan at cool temps, and humidity-triggered fan boost.

---

## ⚙️ Fuzzy Methodology

1. **Fuzzification** — Convert crisp inputs to membership degrees using triangular (trimf) membership functions
2. **Rule Evaluation** — Evaluate all 12 IF-THEN rules using Min (AND) operation
3. **Inference** — Aggregate rule outputs using Max operation (Mamdani method)
4. **Defuzzification** — Convert fuzzy output to crisp value using Centroid method

---

## 🚀 How to Run

### Step 1 — Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 2a — Run Streamlit Dashboard

```bash
streamlit run app.py
```

Open the local URL in your browser (usually `http://localhost:8501`).

### Step 2b — Run CLI Version

```bash
python main.py
```

---

## ☁️ Deploy to Streamlit Community Cloud (Free)

1. Push this project to a **GitHub repository**
2. Go to [https://share.streamlit.io/](https://share.streamlit.io/) and sign in with GitHub
3. Click **"New App"** → select your repo → set **Main file**: `app.py`
4. Click **"Deploy"** — your app will be live at a public URL!

> Streamlit Cloud reads `requirements.txt` automatically and installs all dependencies.

---

## 📦 Libraries Used

| Library        | Version  | Purpose                                  |
|----------------|----------|------------------------------------------|
| `numpy`        | latest   | Array operations & numerical computation |
| `scikit-fuzzy` | latest   | Fuzzy logic control system               |
| `matplotlib`   | latest   | Membership function plots                |
| `pandas`       | latest   | Mode comparison & test results tables    |
| `streamlit`    | latest   | Web dashboard UI                         |

---

## 👥 Team

| GitHub | Role |
|--------|------|
| [@ashuisalluneed](https://github.com/ashuisalluneed)
| [@Nishant2817](https://github.com/Nishant2817) 

---

## 📌 Academic Info

- **Topic**: Smart Air Conditioner Using Fuzzy Logic
- **Language**: Python 3.8+
- **Domain**: Artificial Intelligence / Soft Computing
- **Year**: 2026
