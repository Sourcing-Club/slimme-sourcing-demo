"""Kleine teksthulp voor meldingen aan de gebruiker (Nederlands, B1)."""

import math


def minutes_text(seconds: float) -> str:
    """90 -> '2 minuten', 30 -> '1 minuut'. Altijd naar boven afgerond, zodat het nooit te kort is."""
    minutes = max(1, math.ceil(seconds / 60))
    return "1 minuut" if minutes == 1 else f"{minutes} minuten"
