"""
main.py — CLI version of Smart AC Fuzzy Logic Controller
=========================================================
Run with: python main.py

This file uses the fuzzy_engine module for all fuzzy logic.
It shows:
  - Cooling Level
  - Comfort Level
  - Fan Speed
  - Text explanation of why those values were chosen
"""

import sys
import io

# Force UTF-8 output for Windows console
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Import our fuzzy logic engine
from fuzzy_engine import (
    build_system, compute, get_explanation,
    classify, classify_comfort
)


# ─────────────────────────────────────────────────────────────────────────────
# Helper functions
# ─────────────────────────────────────────────────────────────────────────────

def print_banner():
    print("=" * 58)
    print("     Smart Air Conditioner — Fuzzy Logic Controller")
    print("=" * 58)

def print_result(temp, hum, mode, results):
    """Display the output values in a clean format."""
    cooling_val = results['cooling']
    comfort_val = results['comfort']
    fan_val     = results['fan']

    print(f"\n  [Inputs]")
    print(f"    Temperature  : {temp} C")
    print(f"    Humidity     : {hum} %")
    print(f"    Mode         : {mode}")

    print(f"\n  [Outputs]")
    print(f"    Cooling Level  : {cooling_val}%  ({classify(cooling_val)} Cooling)")
    print(f"    Fan Speed      : {fan_val}%   ({classify(fan_val)} Fan)")
    print(f"    Comfort Level  : {comfort_val}%  ({classify_comfort(comfort_val)} Comfort)")
    print()

def print_explanation(temp, hum, results):
    """Print the text explanation (remove markdown bold markers for CLI)."""
    exp = get_explanation(temp, hum, results)
    # Remove markdown bold (**text**) for plain CLI display
    exp_plain = exp.replace("**", "")
    print("  [Why these values?]")
    for line in exp_plain.split("\n\n"):
        print(f"    {line.strip()}")
    print()

def run_sample_tests():
    """Run predefined test cases to demonstrate the system."""
    print("\n[Sample Test Results]\n")

    test_cases = [
        (10, 20,  "Normal", "Cold & Dry"),
        (22, 45,  "Normal", "Comfortable"),
        (30, 65,  "Normal", "Warm & Humid"),
        (38, 85,  "Normal", "Very Hot & Humid"),
        (38, 85,  "Eco",    "Very Hot but Eco Mode"),
        (38, 85,  "Turbo",  "Very Hot in Turbo Mode"),
        (28, 88,  "Normal", "Humid Day"),
    ]

    print(f"  {'Scenario':<22} {'Temp':>5} {'Hum':>5} {'Mode':>7}  |  "
          f"{'Cooling':>8} {'Fan':>6} {'Comfort':>8} {'Status':>10}")
    print("  " + "-" * 85)

    for temp, hum, mode, label in test_cases:
        s = build_system(mode)
        r = compute(s, temp, hum)
        print(f"  {label:<22} {temp:>4}C {hum:>4}% {mode:>7}  |  "
              f"{r['cooling']:>7}% {r['fan']:>5}% {r['comfort']:>7}%"
              f"  {classify_comfort(r['comfort']):>10}")

    print()

def get_user_input():
    """Ask the user for temperature, humidity, and mode."""
    print("\n[Custom Input]\n")

    try:
        temp = float(input("  Enter Temperature (0–45 C)  : "))
        hum  = float(input("  Enter Humidity    (0–100 %): "))
    except ValueError:
        print("\n  [Error] Please enter numeric values.")
        sys.exit(1)

    if not (0 <= temp <= 45):
        print("\n  [Error] Temperature must be between 0 and 45.")
        sys.exit(1)
    if not (0 <= hum <= 100):
        print("\n  [Error] Humidity must be between 0 and 100.")
        sys.exit(1)

    print("  Select Mode: [1] Eco   [2] Normal   [3] Turbo")
    mode_choice = input("  Mode (1/2/3, default=2): ").strip()
    mode_map = {"1": "Eco", "3": "Turbo"}
    mode = mode_map.get(mode_choice, "Normal")

    return temp, hum, mode


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print_banner()

    # Show demo tests
    run_sample_tests()

    # Get live user input
    temp, hum, mode = get_user_input()

    # Build system and compute
    sim = build_system(mode)
    results = compute(sim, temp, hum)

    # Print results
    print("\n" + "=" * 58)
    print_result(temp, hum, mode, results)
    print_explanation(temp, hum, results)
    print("=" * 58)
