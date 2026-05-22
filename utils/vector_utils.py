# ============================================================
# vector_utils.py — Shared Utilities
# PROJECT OBSIDIAN VECTOR — SURVEILLANCE ENGINE
# ============================================================

import os
import datetime
from typing import Optional

# ── Color palette (Plotly / CSS) ─────────────────────────────
COLORS = {
    "bg":           "#0A0E1A",
    "surface":      "#131929",
    "card":         "#1A2235",
    "border":       "#1E3A5F",
    "accent_blue":  "#00D4FF",
    "accent_green": "#00FF88",
    "accent_red":   "#FF4444",
    "accent_gold":  "#FFD700",
    "text_primary": "#E8F4FD",
    "text_muted":   "#7A9CC0",
    "signal_strong_buy": "#00FF88",
    "signal_buy":        "#4CAF50",
    "signal_hold":       "#FFD700",
    "signal_watch":      "#FF9800",
    "signal_avoid":      "#FF4444",
}

# ── Signal label mapping ─────────────────────────────────────
def score_to_signal(score: float) -> str:
    if score is None:
        return "N/A"
    if score >= 80:  return "STRONG BUY"
    if score >= 65:  return "BUY"
    if score >= 45:  return "HOLD"
    if score >= 30:  return "WATCH"
    return "AVOID"

def signal_color(signal: str) -> str:
    return {
        "STRONG BUY": COLORS["signal_strong_buy"],
        "BUY":        COLORS["signal_buy"],
        "HOLD":       COLORS["signal_hold"],
        "WATCH":      COLORS["signal_watch"],
        "AVOID":      COLORS["signal_avoid"],
    }.get(signal, COLORS["text_muted"])

# ── Formatting helpers ───────────────────────────────────────
def fmt_currency(val: Optional[float], decimals: int = 2) -> str:
    if val is None: return "—"
    if abs(val) >= 1e12: return f"${val/1e12:.2f}T"
    if abs(val) >= 1e9:  return f"${val/1e9:.2f}B"
    if abs(val) >= 1e6:  return f"${val/1e6:.2f}M"
    return f"${val:,.{decimals}f}"

def fmt_pct(val: Optional[float], decimals: int = 1) -> str:
    if val is None: return "—"
    return f"{val * 100:.{decimals}f}%"

def fmt_ratio(val: Optional[float], decimals: int = 2) -> str:
    if val is None: return "—"
    return f"{val:.{decimals}f}x"

def fmt_score(val: Optional[float]) -> str:
    if val is None: return "—"
    return f"{val:.1f}"

# ── Date helpers ─────────────────────────────────────────────
def today_str() -> str:
    return datetime.date.today().isoformat()

def now_str() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def days_ago(n: int) -> str:
    return (datetime.date.today() - datetime.timedelta(days=n)).isoformat()

# ── Asset path helper ────────────────────────────────────────
def asset_path(filename: str) -> str:
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "assets", "logo", filename)

# ── Score bar (text) ─────────────────────────────────────────
def score_bar(score: float, width: int = 20) -> str:
    filled = int((score / 100) * width)
    return "█" * filled + "░" * (width - filled)

# ── Severity mapping for alerts ──────────────────────────────
def severity_color(severity: str) -> str:
    return {
        "HIGH":   COLORS["accent_red"],
        "MEDIUM": COLORS["accent_gold"],
        "LOW":    COLORS["accent_blue"],
        "INFO":   COLORS["text_muted"],
    }.get(severity.upper(), COLORS["text_muted"])

# ── Plotly dark layout template ──────────────────────────────
def plotly_dark_layout(title: str = "", height: int = 400) -> dict:
    return dict(
        title=dict(text=title, font=dict(color=COLORS["text_primary"], size=14)),
        height=height,
        paper_bgcolor=COLORS["surface"],
        plot_bgcolor=COLORS["card"],
        font=dict(color=COLORS["text_primary"], family="Inter, sans-serif"),
        xaxis=dict(gridcolor=COLORS["border"], zerolinecolor=COLORS["border"]),
        yaxis=dict(gridcolor=COLORS["border"], zerolinecolor=COLORS["border"]),
        legend=dict(bgcolor=COLORS["surface"], bordercolor=COLORS["border"]),
        margin=dict(l=40, r=20, t=50, b=40),
    )
