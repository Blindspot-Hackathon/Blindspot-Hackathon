"""Tooltip attributes for chart parts: English text, and Spanish text for the Spanish toggle (docs/assets/tips.js shows them)."""
from html import escape

MONTHS_ES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
MONTHS_EN = "January February March April May June July August September October November December".split()

def ta(en, es=None):
    return f" data-tip=\"{escape(en, quote=True)}\"" + (f" data-tip-es=\"{escape(es, quote=True)}\"" if es else "")

def month_en(ym):   # "2021-04" -> "April 2021"
    return f"{MONTHS_EN[int(ym[5:7]) - 1]} {ym[:4]}"

def month_es(ym):
    return f"{MONTHS_ES[int(ym[5:7]) - 1]} de {ym[:4]}"
