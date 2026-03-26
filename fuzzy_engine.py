"""
fuzzy_engine.py
===============
Core Fuzzy Logic Engine for the Smart Air Conditioner system.
This module is separate from the UI so it can be used by both
app.py (Streamlit) and main.py (CLI).

Outputs:
  - Cooling Level  (0–100%)
  - Comfort Level  (0–100  → maps to Poor / Fair / Good / Excellent)
  - Fan Speed      (0–100  → maps to Low / Medium / High)

Author : [Your Name]
Date   : March 2026
"""

import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl


# ─────────────────────────────────────────────────────────────────────────────
# 1. Universe of Discourse  (the range of valid values for each variable)
# ─────────────────────────────────────────────────────────────────────────────

TEMP_RANGE = np.arange(0, 46, 1)    # 0°C to 45°C
HUM_RANGE  = np.arange(0, 101, 1)   # 0% to 100%
OUT_RANGE  = np.arange(0, 101, 1)   # 0% to 100%  (all outputs)


# ─────────────────────────────────────────────────────────────────────────────
# 2. Build fuzzy system (can be called with different mode offsets)
# ─────────────────────────────────────────────────────────────────────────────

def build_system(mode: str = "Normal"):
    """
    Builds and returns the fuzzy control system simulation.

    mode options:
      - "Eco"    : less aggressive cooling (saves energy)
      - "Normal" : standard rules
      - "Turbo"  : more aggressive cooling (maximum comfort)

    Each mode adjusts the cooling output by shifting membership functions.
    """

    # ── Input Variables ───────────────────────────────────────────────────────
    temperature = ctrl.Antecedent(TEMP_RANGE, 'temperature')
    humidity    = ctrl.Antecedent(HUM_RANGE,  'humidity')

    # ── Output Variables ──────────────────────────────────────────────────────
    cooling  = ctrl.Consequent(OUT_RANGE, 'cooling',  defuzzify_method='centroid')
    comfort  = ctrl.Consequent(OUT_RANGE, 'comfort',  defuzzify_method='centroid')
    fan      = ctrl.Consequent(OUT_RANGE, 'fan',      defuzzify_method='centroid')

    # ─────────────────────────────────────────────────────────────────────────
    # 3. Membership Functions
    # ─────────────────────────────────────────────────────────────────────────

    # --- Temperature (Low / Medium / High) ---
    temperature['low']    = fuzz.trimf(TEMP_RANGE, [0,  0,  22])
    temperature['medium'] = fuzz.trimf(TEMP_RANGE, [18, 27, 36])
    temperature['high']   = fuzz.trimf(TEMP_RANGE, [32, 45, 45])

    # --- Humidity (Low / Medium / High) ---
    humidity['low']    = fuzz.trimf(HUM_RANGE, [0,  0,  40])
    humidity['medium'] = fuzz.trimf(HUM_RANGE, [30, 50, 70])
    humidity['high']   = fuzz.trimf(HUM_RANGE, [60, 100, 100])

    # --- Mode offset: shifts cooling output up or down ---
    # Eco   → cooling peaks are a bit lower (save energy)
    # Turbo → cooling peaks are higher (maximum performance)
    if mode == "Eco":
        c_low, c_med, c_high = [0, 0, 35], [25, 42, 58], [50, 80, 100]
        f_low, f_med, f_high = [0, 0, 35], [25, 42, 58], [50, 75, 100]
    elif mode == "Turbo":
        c_low, c_med, c_high = [0, 0, 45], [35, 55, 72], [65, 100, 100]
        f_low, f_med, f_high = [0, 0, 40], [30, 52, 70], [60, 100, 100]
    else:  # Normal
        c_low, c_med, c_high = [0, 0, 40], [30, 50, 70], [60, 100, 100]
        f_low, f_med, f_high = [0, 0, 40], [30, 50, 70], [60, 100, 100]

    # --- Cooling Level ---
    cooling['low']    = fuzz.trimf(OUT_RANGE, c_low)
    cooling['medium'] = fuzz.trimf(OUT_RANGE, c_med)
    cooling['high']   = fuzz.trimf(OUT_RANGE, c_high)

    # --- Fan Speed ---
    fan['low']    = fuzz.trimf(OUT_RANGE, f_low)
    fan['medium'] = fuzz.trimf(OUT_RANGE, f_med)
    fan['high']   = fuzz.trimf(OUT_RANGE, f_high)

    # --- Comfort Level (fixed — independent of mode) ---
    # Comfort is about how comfortable the room feels, not just cooling
    comfort['poor']      = fuzz.trimf(OUT_RANGE, [0,  0,  30])
    comfort['fair']      = fuzz.trimf(OUT_RANGE, [20, 40, 60])
    comfort['good']      = fuzz.trimf(OUT_RANGE, [50, 70, 85])
    comfort['excellent'] = fuzz.trimf(OUT_RANGE, [75, 100, 100])

    # ─────────────────────────────────────────────────────────────────────────
    # 4. Fuzzy IF-THEN Rules (12 rules covering all combinations)
    # ─────────────────────────────────────────────────────────────────────────

    rules = [
        # ── Low Temperature ──────────────────────────────────────────────────
        # Cool and dry: no cooling needed, everything is comfortable
        ctrl.Rule(temperature['low'] & humidity['low'],
                  [cooling['low'], fan['low'], comfort['excellent']]),

        # Cool and moderate humidity: still comfortable, minor fan
        ctrl.Rule(temperature['low'] & humidity['medium'],
                  [cooling['low'], fan['low'], comfort['good']]),

        # Cool but very humid: feels sticky, a bit of fan helps
        ctrl.Rule(temperature['low'] & humidity['high'],
                  [cooling['medium'], fan['medium'], comfort['fair']]),

        # ── Medium Temperature ────────────────────────────────────────────────
        # Moderate temp and dry: light cooling is enough
        ctrl.Rule(temperature['medium'] & humidity['low'],
                  [cooling['low'], fan['low'], comfort['good']]),

        # Moderate temp and moderate humidity: standard cooling
        ctrl.Rule(temperature['medium'] & humidity['medium'],
                  [cooling['medium'], fan['medium'], comfort['good']]),

        # Moderate temp but high humidity: significantly uncomfortable
        ctrl.Rule(temperature['medium'] & humidity['high'],
                  [cooling['high'], fan['high'], comfort['fair']]),

        # ── High Temperature ──────────────────────────────────────────────────
        # Hot but dry: high cooling, medium fan
        ctrl.Rule(temperature['high'] & humidity['low'],
                  [cooling['medium'], fan['medium'], comfort['fair']]),

        # Hot and moderate humidity: strong cooling needed
        ctrl.Rule(temperature['high'] & humidity['medium'],
                  [cooling['high'], fan['high'], comfort['poor']]),

        # Hot and very humid: maximum cooling required
        ctrl.Rule(temperature['high'] & humidity['high'],
                  [cooling['high'], fan['high'], comfort['poor']]),

        # ── Special edge rules (based on common sense) ────────────────────────
        # Very hot (45C) regardless of humidity → full blast
        ctrl.Rule(temperature['high'],
                  cooling['high']),

        # Very cool (near 0C) regardless of humidity → minimal
        ctrl.Rule(temperature['low'],
                  fan['low']),

        # Very high humidity regardless of temperature → boost fan
        ctrl.Rule(humidity['high'],
                  fan['high']),
    ]

    system     = ctrl.ControlSystem(rules)
    simulation = ctrl.ControlSystemSimulation(system)
    return simulation


# ─────────────────────────────────────────────────────────────────────────────
# 5. Compute outputs
# ─────────────────────────────────────────────────────────────────────────────

def compute(sim, temp: float, hum: float) -> dict:
    """
    Runs the fuzzy simulation and returns a dictionary of all outputs.

    Returns:
        {
          'cooling'  : float (0–100),
          'comfort'  : float (0–100),
          'fan'      : float (0–100),
        }
    """
    sim.input['temperature'] = temp
    sim.input['humidity']    = hum
    sim.compute()

    return {
        'cooling': float(round(sim.output['cooling'], 1)),
        'comfort': float(round(sim.output['comfort'], 1)),
        'fan':     float(round(sim.output['fan'], 1)),
    }


# ─────────────────────────────────────────────────────────────────────────────
# 6. Helper: map crisp output to fuzzy label
# ─────────────────────────────────────────────────────────────────────────────

def classify(value: float, thresholds: tuple = (35, 65)) -> str:
    """Return Low / Medium / High label based on value."""
    if value < thresholds[0]:
        return "Low"
    elif value < thresholds[1]:
        return "Medium"
    return "High"

def classify_comfort(value: float) -> str:
    """Return comfort level label."""
    if value < 25:
        return "Poor"
    elif value < 50:
        return "Fair"
    elif value < 75:
        return "Good"
    return "Excellent"


def heat_index(temp: float, hum: float) -> float:
    """
    Calculates the 'Feels Like' temperature (Heat Index).
    Uses a simplified Steadman approximation valid for temp >= 27C.
    Below 27C, perceived temp is close to actual, so we apply
    a small humidity correction only.

    Reference: Rothfusz regression (NOAA)
    """
    if temp < 27:
        # At cooler temps, high humidity makes it feel slightly warmer
        correction = (hum - 40) / 100 * 1.5  # small adjustment
        feels = temp + correction
    else:
        # Rothfusz simplified formula
        T = temp
        R = hum
        HI = (-8.78469475556
              + 1.61139411    * T
              + 2.33854883889 * R
              - 0.14611605    * T * R
              - 0.012308094   * T**2
              - 0.016424828   * R**2
              + 0.002211732   * T**2 * R
              + 0.00072546    * T * R**2
              - 0.000003582   * T**2 * R**2)
        feels = HI
    return round(feels, 1)

def get_temp_label(temp: float) -> str:
    """Classify temperature into fuzzy label."""
    if temp <= 20:
        return "low"
    elif temp <= 32:
        return "medium"
    return "high"

def get_hum_label(hum: float) -> str:
    """Classify humidity into fuzzy label."""
    if hum <= 35:
        return "low"
    elif hum <= 62:
        return "medium"
    return "high"


# ─────────────────────────────────────────────────────────────────────────────
# 7. Explanation Generator
# ─────────────────────────────────────────────────────────────────────────────

def get_explanation(temp: float, hum: float, ac_target: int, out_temp: int, results: dict) -> str:
    """
    Generates a detailed, human-like explanation of the AC's decisions.
    Takes heat index into account for more realistic reasoning.
    """
    t_label = get_temp_label(temp)
    h_label = get_hum_label(hum)
    feels   = heat_index(temp, hum)
    cooling  = results['cooling']
    comfort  = results['comfort']
    fan      = results['fan']

    c_label  = classify(cooling)
    f_label  = classify(fan)
    co_label = classify_comfort(comfort)

    feels_diff = round(feels - temp, 1)
    lines = []

    # ── Part 1: Condition summary ─────────────────────────────────────────
    lines.append(
        f"🎯 **Target Setpoint:** The AC is instructed to reach **{ac_target}°C**. "
        f"Meanwhile, the outside environment is at **{out_temp}°C**."
    )

    if feels_diff > 3:
        lines.append(
            f"🌡️ The room is currently at **{temp}°C**, but due to **high humidity ({hum}%)**, "
            f"it actually feels like **{feels}°C** — about **{feels_diff}°C warmer**."
        )
    elif feels_diff < -1:
        lines.append(
            f"🌡️ The room is at **{temp}°C** with relatively low humidity ({hum}%), "
            f"so it feels like **{feels}°C** — slightly cooler than the actual reading."
        )
    else:
        lines.append(
            f"🌡️ The room is at **{temp}°C** with {hum}% humidity. "
            f"The perceived temperature is approximately **{feels}°C**."
        )

    # ── Part 2: Decision reasoning ────────────────────────────────────────
    if ac_target < 20 and t_label != "low":
        lines.append(
            f"💬 The aggressive target of {ac_target}°C guarantees a stronger cooling effort from the system."
        )
    
    if out_temp > temp + 10:
        lines.append(
            f"💬 The system detects rapid heat leakage since it is **very hot outside ({out_temp}°C)**, so it slightly boosts cooling."
        )

    if t_label == "low" and h_label == "high":
        lines.append(
            f"💬 Even though the temperature is relatively low, the **high humidity** "
            f"causes discomfort. The system increases cooling and fan speed "
            f"to improve air circulation and reduce moisture."
        )
    elif t_label == "medium" and h_label == "high":
        lines.append(
            f"💬 The temperature is moderate, but **high humidity significantly raises discomfort**. "
            f"The system increases cooling beyond what temperature alone would suggest."
        )
    elif t_label == "high" and h_label == "high":
        lines.append(
            f"💬 Both **high temperature and high humidity** are working against comfort. "
            f"The system is running at maximum capacity to bring the heat index down."
        )
    elif t_label == "high" and h_label == "low":
        lines.append(
            f"💬 The temperature is high, but **low humidity** keeps the heat index close to actual. "
            f"Cooling is set to medium-high rather than maximum to save some energy."
        )
    elif t_label == "low" and h_label == "low":
        lines.append(
            f"💬 Conditions are comfortable. The system is running at **minimal power** — "
            f"just enough to maintain air circulation."
        )
    else:
        lines.append(
            f"💬 Conditions are within a **normal comfort range**. "
            f"Standard fuzzy rules maintain comfort without overusing energy."
        )

    # ── Part 3: Output summary ────────────────────────────────────────────
    lines.append(
        f"⚙️ **Final Decision:** Cooling set to **{cooling}%** ({c_label}), "
        f"Fan Speed at **{fan}%** ({f_label}), "
        f"resulting in an estimated Comfort Level of **{comfort}%** ({co_label})."
    )

    return "\n\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# 8. Membership function arrays (for plotting)
# ─────────────────────────────────────────────────────────────────────────────

def get_mf_arrays(mode: str = "Normal"):
    """
    Returns all membership function arrays for plotting.
    These change based on mode for cooling and fan.
    """
    if mode == "Eco":
        c_low, c_med, c_high = [0, 0, 35], [25, 42, 58], [50, 80, 100]
        f_low, f_med, f_high = [0, 0, 35], [25, 42, 58], [50, 75, 100]
    elif mode == "Turbo":
        c_low, c_med, c_high = [0, 0, 45], [35, 55, 72], [65, 100, 100]
        f_low, f_med, f_high = [0, 0, 40], [30, 52, 70], [60, 100, 100]
    else:  # Normal
        c_low, c_med, c_high = [0, 0, 40], [30, 50, 70], [60, 100, 100]
        f_low, f_med, f_high = [0, 0, 40], [30, 50, 70], [60, 100, 100]

    return {
        'temp': {
            'universe': TEMP_RANGE,
            'low':    fuzz.trimf(TEMP_RANGE, [0,  0,  22]),
            'medium': fuzz.trimf(TEMP_RANGE, [18, 27, 36]),
            'high':   fuzz.trimf(TEMP_RANGE, [32, 45, 45]),
        },
        'hum': {
            'universe': HUM_RANGE,
            'low':    fuzz.trimf(HUM_RANGE, [0,  0,  40]),
            'medium': fuzz.trimf(HUM_RANGE, [30, 50, 70]),
            'high':   fuzz.trimf(HUM_RANGE, [60, 100, 100]),
        },
        'cooling': {
            'universe': OUT_RANGE,
            'low':    fuzz.trimf(OUT_RANGE, c_low),
            'medium': fuzz.trimf(OUT_RANGE, c_med),
            'high':   fuzz.trimf(OUT_RANGE, c_high),
        },
        'comfort': {
            'universe': OUT_RANGE,
            'poor':      fuzz.trimf(OUT_RANGE, [0,  0,  30]),
            'fair':      fuzz.trimf(OUT_RANGE, [20, 40, 60]),
            'good':      fuzz.trimf(OUT_RANGE, [50, 70, 85]),
            'excellent': fuzz.trimf(OUT_RANGE, [75, 100, 100]),
        },
        'fan': {
            'universe': OUT_RANGE,
            'low':    fuzz.trimf(OUT_RANGE, f_low),
            'medium': fuzz.trimf(OUT_RANGE, f_med),
            'high':   fuzz.trimf(OUT_RANGE, f_high),
        },
    }
