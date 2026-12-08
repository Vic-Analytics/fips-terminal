"""The visitor's answers: points per factor and the preferred temperature.

Where the answers live
  st.session_state["points"]        {factor key: points}   the one true copy
  st.session_state["climate_pref"]  preferred temperature, deg F
The input boxes have their own keys (w_rent, w_temp, ...). Streamlit forgets a box's
value when the visitor switches pages, so the panel copies the true values back into
the boxes every time it is drawn, and every change goes through a callback below.

Share link: SHARE SETTINGS writes the answers into the page address, for example
  ?rent=50&jobmkt=15&jobgrowth=5&momentum=5&disaster=10&finance=10&climate=5&temp=60
Opening that address starts a new visit with exactly those answers. Any later change
clears the address, so the address bar never shows settings that are not on screen.
"""
import streamlit as st

from lib.factors import BY_KEY, CLIMATE_PREF, DEFAULT_PRESET, KEYS, POINT_BUDGET, PRESETS
from lib.scoring import weights_from_points

POINTS, TEMP = "points", "climate_pref"
TEMP_WIDGET = "w_temp"


def widget_key(key):
    return f"w_{key}"


# ---- start of a visit --------------------------------------------------------------------
def init_state():
    """Run once per visit: start from the share link if there is a valid one, else BALANCED."""
    if POINTS in st.session_state:
        return
    st.session_state[POINTS] = dict(PRESETS[DEFAULT_PRESET]["points"])
    st.session_state[TEMP] = CLIMATE_PREF["default"]
    st.session_state["url_note"] = None
    loaded, problem = read_share_link()
    if loaded:
        st.session_state[POINTS], st.session_state[TEMP] = loaded
        st.session_state["url_note"] = ("ok", "Settings loaded from the shared link.")
    elif problem:
        st.session_state["url_note"] = ("bad", f"The shared link was not used: {problem} "
                                               f"Starting from {DEFAULT_PRESET} instead.")


def read_share_link():
    """Return ((points, temp), None) for a valid link, (None, reason) for a bad one,
    or (None, None) when the address has no settings in it."""
    qp = st.query_params
    if not any(k in qp for k in KEYS + ["temp"]):
        return None, None
    points = {}
    for k in KEYS:
        raw = qp.get(k, "0")
        if not raw.isdigit() or int(raw) > POINT_BUDGET:
            return None, f"{BY_KEY[k]['label']} must be a whole number from 0 to {POINT_BUDGET}."
        points[k] = int(raw)
    if sum(points.values()) > POINT_BUDGET:
        return None, f"its points add to {sum(points.values())}, more than {POINT_BUDGET}."
    raw = qp.get("temp", str(CLIMATE_PREF["default"]))
    if not raw.isdigit() or not CLIMATE_PREF["min"] <= int(raw) <= CLIMATE_PREF["max"]:
        return None, f"the temperature must be {CLIMATE_PREF['min']}-{CLIMATE_PREF['max']}°F."
    return (points, int(raw)), None


# ---- reading the answers -----------------------------------------------------------------
def current():
    """The visitor's answers and the weights they produce (lib/scoring.py, step 1)."""
    points = dict(st.session_state[POINTS])
    weights, used_equal = weights_from_points(points)
    return points, st.session_state[TEMP], weights, used_equal


def active_preset():
    """Name of the preset the current answers match exactly, or None (CUSTOM)."""
    points, temp = st.session_state[POINTS], st.session_state[TEMP]
    for name, p in PRESETS.items():
        if p["points"] == points and p.get("temp", temp) == temp:
            return name
    return None


def sync_widgets():
    """Copy the true values into the input boxes before they are drawn."""
    for k in KEYS:
        st.session_state[widget_key(k)] = st.session_state[POINTS][k]
    st.session_state[TEMP_WIDGET] = st.session_state[TEMP]


# ---- callbacks (Streamlit runs these before redrawing the page) ---------------------------
def _clear_link():
    """The answers changed, so the share link in the address bar is out of date."""
    st.query_params.clear()
    st.session_state["shared"] = False
    st.session_state["url_note"] = None


def on_points_change(key):
    """A points box changed. Never let the total pass the budget: cap this factor instead."""
    asked = st.session_state[widget_key(key)]
    asked = 0 if asked is None else max(0, int(asked))
    others = sum(v for k, v in st.session_state[POINTS].items() if k != key)
    allowed = POINT_BUDGET - others
    if asked > allowed:
        st.session_state["over"] = (BY_KEY[key]["label"], asked, allowed)
        asked = allowed
    st.session_state[POINTS][key] = asked
    _clear_link()


def on_temp_change():
    st.session_state[TEMP] = int(st.session_state[TEMP_WIDGET])
    _clear_link()


def apply_preset(name):
    p = PRESETS[name]
    st.session_state[POINTS] = dict(p["points"])
    if "temp" in p:
        st.session_state[TEMP] = p["temp"]
    _clear_link()


def apply_quiz(points, temp):
    """The quiz's answers become the visitor's points (and temperature), like a preset.
    The panel then shows them as usual, and every box can still be edited."""
    st.session_state[POINTS] = dict(points)
    if temp is not None:
        st.session_state[TEMP] = temp
    _clear_link()
    st.session_state["url_note"] = ("ok", "Points set by the quiz. Edit any box to adjust them.")


def reset():
    """Back to where a new visitor starts: BALANCED and the default temperature."""
    apply_preset(DEFAULT_PRESET)
    st.session_state[TEMP] = CLIMATE_PREF["default"]


def share():
    """Write the answers into the page address so the link reproduces this ranking."""
    params = {k: str(v) for k, v in st.session_state[POINTS].items()}
    params["temp"] = str(st.session_state[TEMP])
    st.query_params.from_dict(params)
    st.session_state["shared"] = True
