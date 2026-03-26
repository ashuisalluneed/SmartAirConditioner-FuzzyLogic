"""
app.py — Smart Air Conditioner | Fuzzy Logic Dashboard
=======================================================
Run with: python -m streamlit run app.py

Features:
  - Smart Summary Dashboard (Heat Index, Feels Like, Comfort Badge)
  - Real-time: Cooling Level, Comfort Level, Fan Speed
  - Mode selector: Eco / Normal / Turbo
  - Energy Usage Indicator per mode
  - Preset buttons: Hot Day, Humid Day, Comfortable, Cold Day
  - Detailed human-like explanation with heat index reasoning
  - Mode Comparison Table (Eco vs Normal vs Turbo)
  - Membership function charts for all variables
  - Active rule highlighted in rule table
"""

import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd

from fuzzy_engine import (
    build_system, compute, get_explanation, get_mf_arrays,
    classify, classify_comfort, get_temp_label, get_hum_label,
    heat_index
)


# ─────────────────────────────────────────────────────────────────────────────
# Page Config
# ─────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Smart AC | Fuzzy Logic",
    page_icon="❄️",
    layout="wide",
)

st.markdown("""
<style>
    /* ── Light mode defaults ─────────────────────────── */
    :root {
        --card-bg:         #f4f8ff;
        --card-border:     #d0e4ff;
        --card-red-bg:     #fff4f4;
        --card-red-border: #ffcccc;
        --card-green-bg:   #f2fff4;
        --card-green-brd:  #b2dfdb;
        --card-amber-bg:   #fffbf0;
        --card-amber-brd:  #ffe0a0;
        --exp-bg:          #f0f7ff;
        --exp-text:        #1a1a2e;
        --feels-muted:     #666;
    }

    /* ── Dark mode overrides ─────────────────────────── */
    @media (prefers-color-scheme: dark) {
        :root {
            --card-bg:         #1e2a3a;
            --card-border:     #2e4a6a;
            --card-red-bg:     #2a1a1a;
            --card-red-border: #7a3333;
            --card-green-bg:   #1a2a1e;
            --card-green-brd:  #2e6a4a;
            --card-amber-bg:   #2a2210;
            --card-amber-brd:  #7a6020;
            --exp-bg:          #1a2535;
            --exp-text:        #d0e8ff;
            --feels-muted:     #aaa;
        }
    }

    .block-container { padding-top: 1.2rem; }
    div[data-testid="stMetricValue"] { font-size: 1.55rem; font-weight: 700; }

    .card {
        background: var(--card-bg);
        border-radius: 12px;
        padding: 1rem 1.2rem;
        border: 1px solid var(--card-border);
        margin-bottom: 0.5rem;
    }
    .card-red   { background: var(--card-red-bg);   border: 1px solid var(--card-red-border); }
    .card-green { background: var(--card-green-bg);  border: 1px solid var(--card-green-brd); }
    .card-amber { background: var(--card-amber-bg);  border: 1px solid var(--card-amber-brd); }

    .section-title {
        font-size: 1.1rem; font-weight: 700;
        color: #1a73e8; margin-bottom: 0.3rem;
    }
    .feels-big {
        font-size: 2.2rem; font-weight: 800;
        line-height: 1.1;
    }
    .feels-label {
        font-size: 0.8rem;
        color: var(--feels-muted);
        margin-top: 2px;
    }
    .explanation-box {
        background: var(--exp-bg);
        color: var(--exp-text);
        border-left: 5px solid #1a73e8;
        padding: 1.1rem 1.3rem;
        border-radius: 8px;
        line-height: 1.7;
    }
    .energy-badge {
        display: inline-block;
        padding: 4px 16px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.9rem;
    }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Cached fuzzy system (rebuilds per mode)
# ─────────────────────────────────────────────────────────────────────────────

@st.cache_resource
def get_system(mode: str):
    return build_system(mode)


# ─────────────────────────────────────────────────────────────────────────────
# Utility: gauge bar
# ─────────────────────────────────────────────────────────────────────────────

def gauge_bar(value: float, color: str, suffix: str = "%"):
    pct = max(0, min(100, value))
    st.markdown(f"""
    <div style="background:#e0e0e0;border-radius:8px;height:24px;width:100%;margin-bottom:6px;">
        <div style="background:{color};width:{pct}%;height:24px;border-radius:8px;
                    display:flex;align-items:center;justify-content:flex-end;
                    padding-right:10px;color:white;font-weight:bold;font-size:13px;">
            {pct}{suffix}
        </div>
    </div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Utility: membership chart
# ─────────────────────────────────────────────────────────────────────────────

def plot_mf(ax, universe, mf_dict, current_val, title, xlabel, colors):
    for (label, arr), color in zip(mf_dict.items(), colors):
        ax.plot(universe, arr, color=color, linewidth=2, label=label.capitalize())
        ax.fill_between(universe, arr, alpha=0.08, color=color)
    ax.axvline(x=current_val, color='#222', linestyle='--', linewidth=1.8,
               label=f"Now: {current_val}")
    ax.axvspan(max(0, current_val - 0.8), min(universe[-1], current_val + 0.8),
               alpha=0.25, color='gold')
    ax.set_title(title, fontsize=10, fontweight='bold')
    ax.set_xlabel(xlabel, fontsize=9)
    ax.set_ylabel("Degree", fontsize=9)
    ax.set_ylim(0, 1.2)
    ax.legend(fontsize=8)
    ax.grid(True, linestyle='--', alpha=0.3)


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## ⚙️ AC Settings")
    st.markdown("---")

    mode = st.radio(
        "**Operating Mode:**",
        ["🌿 Eco", "⚡ Normal", "🚀 Turbo"],
        index=1,
        help="Eco saves energy · Normal is balanced · Turbo maximizes cooling"
    )
    mode_clean = mode.split(" ")[1]

    mode_info = {
        "Eco":    ("🌿", "#2e7d32", "Eco Mode — Gentle cooling, lower energy use. Best for mild weather."),
        "Normal": ("⚡", "#1565c0", "Normal Mode — Balanced performance for everyday comfort."),
        "Turbo":  ("🚀", "#b71c1c", "Turbo Mode — Maximum cooling power. Best for extreme conditions."),
    }
    icon, color, text = mode_info[mode_clean]
    st.markdown(f'<div style="color:{color};font-weight:600;">{icon} {text}</div>',
                unsafe_allow_html=True)

    # Energy usage
    energy_map = {
        "Eco":    ("Low",    "#388e3c", "#e8f5e9"),
        "Normal": ("Medium", "#f57c00", "#fff8e1"),
        "Turbo":  ("High",   "#c62828", "#ffebee"),
    }
    e_label, e_color, e_bg = energy_map[mode_clean]
    st.markdown("---")
    st.markdown("**⚡ Energy Usage:**")
    st.markdown(f"""
    <div style="background:{e_bg};border:1px solid {e_color};border-radius:8px;
                padding:8px 14px;margin-top:4px;">
        <span style="color:{e_color};font-weight:700;font-size:1rem;">{e_label}</span>
        <span style="color:#777;font-size:0.85rem;"> — {mode_clean} Mode</span>
    </div>""", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("**🎯 Quick Presets:**")

    if "preset_temp" not in st.session_state:
        st.session_state.preset_temp = 30
        st.session_state.preset_hum  = 60

    col_p1, col_p2 = st.columns(2)
    if col_p1.button("☀️ Hot Day",      use_container_width=True): st.session_state.preset_temp, st.session_state.preset_hum = 40, 35
    if col_p2.button("💦 Humid Day",    use_container_width=True): st.session_state.preset_temp, st.session_state.preset_hum = 28, 88
    if col_p1.button("😊 Comfortable",  use_container_width=True): st.session_state.preset_temp, st.session_state.preset_hum = 22, 45
    if col_p2.button("🥶 Cold Day",     use_container_width=True): st.session_state.preset_temp, st.session_state.preset_hum = 10, 30

    st.markdown("---")
    st.caption("📚 B.Tech Final Year Project\nFuzzy Logic — 2026")


# ─────────────────────────────────────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────────────────────────────────────

st.markdown(f'<h1 style="color:#1a73e8;margin-bottom:0;">❄️ Smart Air Conditioner</h1>', unsafe_allow_html=True)
st.markdown(f'<p style="color:#777;margin-top:4px;">Fuzzy Logic Control System &nbsp;|&nbsp; Mode: {mode} &nbsp;|&nbsp; Energy: <b style="color:{e_color};">{e_label}</b></p>', unsafe_allow_html=True)
st.markdown("---")


# ─────────────────────────────────────────────────────────────────────────────
# Input Sliders
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="section-title">🌡️ Environment & AC Settings</div>', unsafe_allow_html=True)
sl_col1, sl_col2, sl_col3, sl_col4 = st.columns(4)
with sl_col1:
    ac_target = st.slider("🎯 AC Target Temp (°C)", 16, 24, value=22, step=1)
with sl_col2:
    out_temp = st.slider("☀️ Outside Temp (°C)", -10, 50,
                     value=min(50, st.session_state.preset_temp + 5), step=1)
with sl_col3:
    temp = st.slider("🏠 Room Temp (°C)", 0, 45,
                     value=st.session_state.preset_temp, step=1)
with sl_col4:
    hum = st.slider("💧 Humidity (%)", 0, 100,
                    value=st.session_state.preset_hum, step=1)

st.session_state.preset_temp = temp
st.session_state.preset_hum  = hum


# ─────────────────────────────────────────────────────────────────────────────
# Compute
# ─────────────────────────────────────────────────────────────────────────────

# Adjust the 'effective' temperature seen by the fuzzy engine based on AC target and outside temp.
# If AC target is 16 (max cold), it treats room temp as hotter. If 24 (min cold), treats as cooler.
# Also adds a slight penalty if outside temp is very hot compared to room temp.
base_target = 22 # The fuzzy engine's implicit comfortable target
target_diff = base_target - ac_target
out_leakage = max(0, out_temp - temp) * 0.15
effective_temp = temp + target_diff + out_leakage
effective_temp = max(0, min(45, effective_temp))

sim     = get_system(mode_clean)
results = compute(sim, effective_temp, hum)

cooling_val = results['cooling']
comfort_val = results['comfort']
fan_val     = results['fan']
feels_val   = heat_index(temp, hum)
feels_diff  = round(feels_val - temp, 1)

cooling_label = classify(cooling_val)
fan_label     = classify(fan_val)
comfort_label = classify_comfort(comfort_val)
t_label       = get_temp_label(temp)
h_label       = get_hum_label(hum)


# ─────────────────────────────────────────────────────────────────────────────
# Smart Dashboard Summary
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="section-title">📊 Smart Dashboard</div>', unsafe_allow_html=True)

d1, d2, d3, d4 = st.columns(4)

with d1:
    st.markdown(f"""
    <div class="card">
        <div class="feels-label">🏠 Room Temperature</div>
        <div class="feels-big" style="color:#1565c0;">{temp}°C</div>
        <div class="feels-label">Target: <b>{ac_target}°C</b> | Out: <b>{out_temp}°C</b></div>
    </div>""", unsafe_allow_html=True)

with d2:
    st.markdown(f"""
    <div class="card">
        <div class="feels-label">💧 Humidity</div>
        <div class="feels-big" style="color:#0288d1;">{hum}%</div>
        <div class="feels-label">Fuzzy: <b>{h_label.capitalize()}</b></div>
    </div>""", unsafe_allow_html=True)

with d3:
    feels_color = "#d32f2f" if feels_val > temp + 3 else ("#388e3c" if feels_val < temp else "#f57c00")
    diff_text   = f"(+{feels_diff}°C)"  if feels_diff > 0 else f"({feels_diff}°C)" if feels_diff < 0 else "(±0)"
    st.markdown(f"""
    <div class="card">
        <div class="feels-label">🔥 Feels Like</div>
        <div class="feels-big" style="color:{feels_color};">{feels_val}°C</div>
        <div class="feels-label">Heat Index <b>{diff_text}</b></div>
    </div>""", unsafe_allow_html=True)

with d4:
    comfort_colors = {
        "Poor": ("#c62828", "#ffebee"),
        "Fair": ("#f57c00", "#fff8e1"),
        "Good": ("#2e7d32", "#e8f5e9"),
        "Excellent": ("#1565c0", "#e3f2fd"),
    }
    co_fg, co_bg = comfort_colors.get(comfort_label, ("#333", "#eee"))
    st.markdown(f"""
    <div class="card" style="background:{co_bg};border-color:{co_fg}44;">
        <div class="feels-label">😊 Comfort Level</div>
        <div class="feels-big" style="color:{co_fg};">{comfort_val}%</div>
        <div class="feels-label"><b style="color:{co_fg};">{comfort_label}</b></div>
    </div>""", unsafe_allow_html=True)

st.markdown("---")


# ─────────────────────────────────────────────────────────────────────────────
# Main Output Panel
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="section-title">🖥️ AC System Outputs</div>', unsafe_allow_html=True)
out1, out2, out3 = st.columns(3)

# Cooling
cool_color = "#ef5350" if cooling_val >= 65 else ("#ffa726" if cooling_val >= 35 else "#4fc3f7")
with out1:
    st.metric("❄️ Cooling Level", f"{cooling_val}%", delta=cooling_label)
    gauge_bar(cooling_val, cool_color)

# Fan Speed
fan_color = "#8d6e63" if fan_val >= 65 else ("#7986cb" if fan_val >= 35 else "#80cbc4")
with out2:
    st.metric("💨 Fan Speed", f"{fan_val}%", delta=fan_label)
    gauge_bar(fan_val, fan_color)

# Comfort label badge
with out3:
    st.metric("😊 Comfort Level", f"{comfort_val}%", delta=comfort_label)
    gauge_bar(comfort_val, co_fg)

# Status banner
if comfort_label == "Excellent":
    st.success("✅ Room conditions are **Excellent**. The AC is running efficiently at minimal power.")
elif comfort_label == "Good":
    st.info("👍 Room conditions are **Good**. A slight adjustment is keeping you comfortable.")
elif comfort_label == "Fair":
    st.warning("⚠️ Room conditions are **Fair**. The AC is actively working to improve comfort.")
else:
    st.error("🔴 Room conditions are **Poor**. Heat index is high — AC running at maximum capacity.")

st.markdown("---")


# ─────────────────────────────────────────────────────────────────────────────
# System Explanation
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="section-title">💬 Why did the AC make this decision?</div>', unsafe_allow_html=True)

explanation = get_explanation(temp, hum, ac_target, out_temp, results)
# Render markdown bold inside the HTML box
exp_html = explanation.replace("**",  "<b>", 1)
for _ in range(30):
    exp_html = exp_html.replace("**", "</b>", 1).replace("**", "<b>", 1)
exp_html = exp_html.replace("\n\n", "<br><br>")

st.markdown(f'<div class="explanation-box">{exp_html}</div>', unsafe_allow_html=True)
st.markdown("---")


# ─────────────────────────────────────────────────────────────────────────────
# Mode Comparison Table
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="section-title">📊 Mode Comparison (Same Conditions)</div>', unsafe_allow_html=True)
st.write(f"How the system responds to Room **{temp}°C (Target {ac_target}°C)** / **{hum}% humidity**:")

comparison_rows = []
for m in ["Eco", "Normal", "Turbo"]:
    s = get_system(m)
    r = compute(s, effective_temp, hum)
    e_lbl, e_col, _ = energy_map[m]
    comparison_rows.append({
        "Mode":           f"{mode_info[m][0]} {m}",
        "Cooling (%)":    r['cooling'],
        "Fan Speed (%)":  r['fan'],
        "Comfort (%)":    r['comfort'],
        "Comfort Label":  classify_comfort(r['comfort']),
        "Energy Usage":   e_lbl,
    })

comp_df = pd.DataFrame(comparison_rows)

def highlight_mode(row):
    """Highlight the currently selected mode row."""
    if mode_clean in row["Mode"]:
        return ['background-color: #dbeafe; color: #1e3a8a; font-weight:bold'] * len(row)
    return [''] * len(row)

st.dataframe(
    comp_df.style.apply(highlight_mode, axis=1),
    use_container_width=True,
    hide_index=True
)
st.caption(f"🔵 Highlighted row = currently selected mode ({mode_clean})")
st.markdown("---")


# ─────────────────────────────────────────────────────────────────────────────
# Membership Function Charts
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="section-title">📈 Membership Function Visualization</div>', unsafe_allow_html=True)
st.write("Dashed line + gold highlight shows where current input/output falls on each fuzzy set.")

mf = get_mf_arrays(mode_clean)
fig, axes = plt.subplots(2, 3, figsize=(15, 7))
fig.patch.set_facecolor('#fafafa')
fig.suptitle("Fuzzy Membership Functions", fontsize=12, fontweight='bold')

COLORS_IN  = ['#4fc3f7', '#66bb6a', '#ef5350']
COLORS_OUT = ['#4fc3f7', '#66bb6a', '#ef5350']
COLORS_CMF = ['#ef5350', '#ffa726', '#66bb6a', '#1a73e8']

# Row 1 — Inputs + Cooling
plot_mf(axes[0,0], mf['temp']['universe'],
        {'low': mf['temp']['low'], 'medium': mf['temp']['medium'], 'high': mf['temp']['high']},
        temp, "Temperature Input", "°C", COLORS_IN)

plot_mf(axes[0,1], mf['hum']['universe'],
        {'low': mf['hum']['low'], 'medium': mf['hum']['medium'], 'high': mf['hum']['high']},
        hum, "Humidity Input", "%", COLORS_IN)

plot_mf(axes[0,2], mf['cooling']['universe'],
        {'low': mf['cooling']['low'], 'medium': mf['cooling']['medium'], 'high': mf['cooling']['high']},
        cooling_val, f"Cooling Output ({cooling_val}%)", "%", COLORS_OUT)

# Row 2 — Fan + Comfort + Heat Index visual
plot_mf(axes[1,0], mf['fan']['universe'],
        {'low': mf['fan']['low'], 'medium': mf['fan']['medium'], 'high': mf['fan']['high']},
        fan_val, f"Fan Speed Output ({fan_val}%)", "%", ['#80cbc4','#7986cb','#8d6e63'])

plot_mf(axes[1,1], mf['comfort']['universe'],
        {'poor': mf['comfort']['poor'], 'fair': mf['comfort']['fair'],
         'good': mf['comfort']['good'], 'excellent': mf['comfort']['excellent']},
        comfort_val, f"Comfort Level Output ({comfort_val}%)", "%", COLORS_CMF)

# Heat Index comparison bar
ax_hi = axes[1,2]
categories = ['Actual Temp', 'Feels Like']
values     = [temp, feels_val]
bar_colors = ['#42a5f5', '#ef5350' if feels_val > temp else '#66bb6a']
bars = ax_hi.bar(categories, values, color=bar_colors, width=0.4, edgecolor='white', linewidth=1.5)
for bar, val in zip(bars, values):
    ax_hi.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
               f"{val}°C", ha='center', va='bottom', fontweight='bold', fontsize=11)
ax_hi.set_title("Heat Index (Feels Like)", fontsize=10, fontweight='bold')
ax_hi.set_ylabel("Temperature (°C)")
ax_hi.set_ylim(0, max(values) + 10)
ax_hi.grid(True, linestyle='--', alpha=0.3, axis='y')
diff_label = f"+{feels_diff}°C hotter" if feels_diff > 0 else f"{abs(feels_diff)}°C cooler" if feels_diff < 0 else "Same as actual"
ax_hi.set_xlabel(f"Perceived: {diff_label}", fontsize=9, color='#555')

plt.tight_layout()
st.pyplot(fig)
plt.close(fig)
st.markdown("---")


# ─────────────────────────────────────────────────────────────────────────────
# Fuzzy Rule Table
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="section-title">📋 Fuzzy Rule Base</div>', unsafe_allow_html=True)

rule_data = {
    "Rule": [f"Rule {i+1}" for i in range(9)],
    "If Temp":    ["Low","Low","Low","Medium","Medium","Medium","High","High","High"],
    "If Humidity":["Low","Medium","High","Low","Medium","High","Low","Medium","High"],
    "→ Cooling":  ["Low","Low","Medium","Low","Medium","High","Medium","High","High"],
    "→ Fan":      ["Low","Low","Medium","Low","Medium","High","Medium","High","High"],
    "→ Comfort":  ["Excellent","Good","Fair","Good","Good","Fair","Fair","Poor","Poor"],
}

df = pd.DataFrame(rule_data)
df.index = df.index + 1

active_row = None
t_cap, h_cap = t_label.capitalize(), h_label.capitalize()
for i, (t, h) in enumerate(zip(rule_data["If Temp"], rule_data["If Humidity"])):
    if t == t_cap and h == h_cap:
        active_row = i + 1
        break

def highlight_rule(row):
    if active_row is not None and row.name == active_row:
        return ['background-color:#c8e6c9;font-weight:bold;color:#1b5e20'] * len(row)
    return [''] * len(row)

st.dataframe(df.style.apply(highlight_rule, axis=1), use_container_width=True)
st.caption("🟢 Highlighted = active rule for current conditions")
st.markdown("---")


# ─────────────────────────────────────────────────────────────────────────────
# Sample Test Cases Table
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="section-title">🔬 Sample Test Results</div>', unsafe_allow_html=True)

sample_cases = [
    (10, 25, "Normal"), (22, 45, "Normal"), (28, 88, "Normal"),
    (32, 70, "Normal"), (38, 85, "Normal"),
    (38, 85, "Eco"),    (38, 85, "Turbo"),  (40, 35, "Normal"),
]

rows = []
for t, h, m in sample_cases:
    s  = get_system(m)
    out_leak_sample = max(0, t + 5 - t) * 0.15 # Assume out_temp is t+5 for sample cases
    eff_t = t + target_diff + out_leak_sample
    eff_t = max(0, min(45, eff_t))
    r  = compute(s, eff_t, h)
    fi = heat_index(t, h)
    rows.append({
        "Room Temp (°C)": t,
        "Humidity (%)": h,
        "Feels Like":   fi,
        "Mode":         m,
        "Cooling (%)":  r['cooling'],
        "Fan (%)":      r['fan'],
        "Comfort (%)":  r['comfort'],
        "Status":       classify_comfort(r['comfort']),
    })

st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

st.markdown("---")
st.caption("Smart Air Conditioner | Fuzzy Logic System | B.Tech Final Year Project | 2026")
