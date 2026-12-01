"""Leaflet sea map with the Live Operations icons (plant, factory, ship), used on Control Center and Shipping."""
import json
from pathlib import Path

import streamlit.components.v1 as components

from i18n import T
from shared.config import PLANTS

HTML = Path(__file__).resolve().parent / "supplymap.html"  # read per call, so edits show without a restart
WORDS = ("Factory (load port)", "days left", "d", "Safe", "Watch", "Critical")


def show(world, height=470, names=False, track=None):
    """world = orchestrator /world; track = [[lat, lon], ...] drawn in violet."""
    snap = {"plants": world.get("plants", []), "vessels": world.get("vessels", [])}
    words = {w: T(w) for w in WORDS} | {p["region"]: T(p["region"]) for p in PLANTS}
    components.html(HTML.read_text(encoding="utf-8").replace("__WORLD__", json.dumps(snap)).replace("__TR__", json.dumps(words))
                    .replace("__REGION__", json.dumps({p["id"]: p["region"] for p in PLANTS}))
                    .replace("__OPT__", json.dumps({"names": names, "track": track or []})), height=height)
