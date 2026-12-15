# ============================================================
#  TRAVEL ORGANIZER v8 - Phase 2: pages with a top menu,
#  a Today home screen, a Settings page, one Add box and the
#  chat inside the Assistant. Keeps all Phase 1 speed-ups.
#  Engine: core.py · Design: ui.py · Stats/photos: extras.py ·
#  Morning digest: digest.py
# ============================================================
import json
from datetime import datetime, time, timedelta, timezone
from urllib.parse import quote_plus

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

import chat
import core
import digest
import extras
import ui

st.set_page_config(page_title="Travel Organizer", page_icon="✈️", layout="wide")

# ----- Dark mode (remembered in the page link as ?mode=dark) -----
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = st.query_params.get("mode") == "dark"
DARK = bool(st.session_state.dark_mode)
ui.apply_theme(dark=DARK)

# ----- Extra styles: top menu bar, calmer updates, slim trip strip -----
APP_CSS = """
header[data-testid="stHeader"] {
  background: rgba(247,248,252,.88) !important; border-bottom: 1px solid #E6E9F2;
  backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
}
.block-container { padding-top: 4.8rem !important; }
/* Don't replay the card animations on every click */
.tile, .day, .bdg, [class*="st-key-res_"], [class*="st-key-pend_"], [class*="st-key-act_"] {
  animation: none !important;
}
/* Don't grey out the page while it updates */
[data-stale="true"], .stale-element { opacity: 1 !important; transition: none !important; }
[data-testid="stPopover"] button { padding: .3rem .45rem; min-height: 2.3rem; }
[data-testid="stPopoverBody"] { border-radius: 14px; }
div[role="dialog"] { border-radius: 20px !important; }
/* Slim trip strip at the top of each page */
.strip {
  display: flex; align-items: center; justify-content: space-between; gap: .6rem;
  flex-wrap: wrap; color: #fff; border-radius: 16px; padding: .75rem 1.1rem;
  margin: 0 0 1rem; background: linear-gradient(120deg, __C1__, __C2__ 60%, __C3__);
  box-shadow: 0 10px 24px rgba(__RGB__,.22);
}
.strip-title { font-family: 'Poppins', sans-serif; font-weight: 700; font-size: 1.1rem; }
.strip-sub { font-size: .85rem; opacity: .95; }
@media (max-width: 640px) {
  .block-container { padding-top: 4.2rem !important; }
  .strip { flex-direction: column; align-items: flex-start; gap: .15rem; }
}
"""
DARK_APP_CSS = """
header[data-testid="stHeader"] {
  background: rgba(11,18,32,.88) !important; border-bottom-color: #1F2A44;
}
header[data-testid="stHeader"] a, header[data-testid="stHeader"] a *,
header[data-testid="stHeader"] span { color: #E2E8F0 !important; }
div[role="dialog"], [data-testid="stPopoverBody"] {
  background: #111A2E !important; border: 1px solid #1F2A44 !important;
}
div[role="dialog"] p, div[role="dialog"] label, div[role="dialog"] li,
div[role="dialog"] h1, div[role="dialog"] h2, div[role="dialog"] h3,
div[role="dialog"] [data-testid="stWidgetLabel"], [data-testid="stPopoverBody"] p {
  color: #E2E8F0 !important;
}
div[role="dialog"] button[aria-label="Close"] { color: #E2E8F0 !important; }
[data-testid="stPageLink"] a, [data-testid="stPageLink"] a * { color: #E2E8F0 !important; }
"""
st.markdown("<style>" + ui._fill(APP_CSS) + (ui._fill(DARK_APP_CSS) if DARK else "")
            + "</style>", unsafe_allow_html=True)

CALENDAR_HELP = """
**Google Calendar (on a computer):**
1. Tip: first create a new calendar for this trip (left side → **Other calendars → + → Create new calendar**).
2. Click ⚙️ **Settings → Import & export → Import**.
3. Select the downloaded `.ics` file, choose your trip calendar, and click **Import**.

**iPhone / iPad:** open the downloaded file and tap **Add All**.

**Outlook:** **Calendar → Add calendar → Upload from file**.

**Changed your reservations?** Delete the trip calendar, recreate it and import the new file.
"""


# ---------- Optional password protection ----------
def password_gate():
    required = st.secrets.get("APP_PASSWORD", "")
    if not required or st.session_state.get("auth_ok"):
        return True
    ui.hero("Travel Organizer", "Please enter the password to continue.")
    entered = st.text_input("App password", type="password")
    if entered == required:
        st.session_state.auth_ok = True
        st.rerun()
    elif entered:
        st.error("Wrong password")
    return False


if not password_gate():
    st.stop()


# ============================================================
#  REMEMBERED (CACHED) DATA
# ============================================================
@st.cache_data(ttl=120, show_spinner=False)
def cached_rows(trip_id):
    return core.load_reservations(trip_id)


@st.cache_data(ttl=120, show_spinner=False)
def cached_insights(trip_id):
    return core.load_insights(trip_id)


@st.cache_data(ttl=60, show_spinner=False)
def cached_emails():
    return core.recent_emails(20)


@st.cache_data(ttl=300, show_spinner=False)
def lifetime_stats():
    try:
        return extras.lifetime()
    except Exception:
        return {"trips": 0, "bookings": 0, "flights": 0, "km": 0, "places": 0}


@st.cache_data(ttl=3 * 3600, show_spinner=False)
def forecast_for(lat, lon):
    try:
        return core.fetch_forecast(lat, lon)
    except Exception:
        return {}


@st.cache_data(show_spinner=False, max_entries=20)
def pdf_for(name, rows_json):
    return core.build_pdf(name, json.loads(rows_json))


@st.cache_data(show_spinner=False, max_entries=20)
def ics_for(name, rows_json):
    return core.build_ics(json.loads(rows_json), name)


@st.cache_data(ttl=300, show_spinner=False)
def auto_check_inbox():
    try:
        result = core.check_inbox(max_emails=5, days=60)
    except Exception as e:
        result = {"enabled": True, "processed": [], "error": str(e)}
    result["checked_at"] = datetime.now(timezone.utc).isoformat()
    return result


def invalidate():
    """Forget remembered data so the next page load reads fresh data."""
    for f in (cached_rows, cached_insights, cached_emails, lifetime_stats):
        f.clear()


def done(message, balloons=False):
    """After a change: clear remembered data, remember a message, reload the page."""
    invalidate()
    st.session_state["_flash"] = (message, balloons)
    st.rerun()


_flash = st.session_state.pop("_flash", None)
if _flash:
    st.toast(_flash[0])
    if _flash[1]:
        st.balloons()


# ============================================================
#  SMALL HELPERS
# ============================================================
def icon_for(r):
    return core.TYPE_ICONS.get((r.get("type") or "other").lower(), "📌")


def saved_message(res):
    return (f"Saved: {res['added']} new, {res['updated']} updated, "
            f"{res['skipped']} duplicate(s) skipped")


def style_fig(fig, height=320):
    grid = "#1F2A44" if DARK else "#E2E8F0"
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter, sans-serif",
                                color="#E2E8F0" if DARK else "#334155"),
                      legend=dict(orientation="h", y=-0.2, title_text=""))
    fig.update_xaxes(gridcolor=grid, zeroline=False, title_text="")
    fig.update_yaxes(gridcolor=grid, zeroline=False, title_text="")
    return fig


def show_chart(fig, key):
    st.plotly_chart(fig, use_container_width=True, theme=None,
                    config={"displayModeBar": False}, key=key)


def edit_form(r, approve=False):
    """Form to edit one reservation (shown inside the pop-up window)."""
    rid = r["id"]
    types = list(core.TYPE_ICONS)
    current = (r.get("type") or "other").lower()
    with st.form(f"edit_form_{rid}"):
        c1, c2 = st.columns([1, 3])
        e_type = c1.selectbox("Type", types, key=f"e_type_{rid}",
                              index=types.index(current) if current in types else types.index("other"))
        e_title = c2.text_input("Title", value=r.get("title") or "", key=f"e_title_{rid}")
        c3, c4, c5, c6 = st.columns(4)
        e_sd = c3.date_input("Start date", value=core.parse_date(r.get("start_date")),
                             format="YYYY-MM-DD", key=f"e_sd_{rid}")
        e_st = c4.text_input("Start time (HH:MM)", value=r.get("start_time") or "", key=f"e_st_{rid}")
        e_ed = c5.date_input("End date", value=core.parse_date(r.get("end_date")),
                             format="YYYY-MM-DD", key=f"e_ed_{rid}")
        e_et = c6.text_input("End time (HH:MM)", value=r.get("end_time") or "", key=f"e_et_{rid}")
        c7, c8, c9 = st.columns(3)
        e_loc = c7.text_input("Location", value=r.get("location") or "", key=f"e_loc_{rid}")
        e_prov = c8.text_input("Provider", value=r.get("provider") or "", key=f"e_prov_{rid}")
        e_conf = c9.text_input("Confirmation #", value=r.get("confirmation_number") or "",
                               key=f"e_conf_{rid}")
        e_det = st.text_area("Details", value=r.get("details") or "", key=f"e_det_{rid}")
        submitted = st.form_submit_button("💾 Save & approve" if approve else "💾 Save changes",
                                          type="primary")
    if submitted:
        try:
            core.update_reservation(rid, {
                "type": e_type, "title": e_title,
                "start_date": e_sd.isoformat() if e_sd else None, "start_time": e_st,
                "end_date": e_ed.isoformat() if e_ed else None, "end_time": e_et,
                "location": e_loc, "provider": e_prov,
                "confirmation_number": e_conf, "details": e_det}, approve=approve)
        except Exception as e:
            st.error(f"Could not save: {e}")
        else:
            done("✅ Booking saved and approved" if approve else "💾 Changes saved")


@st.dialog("Booking details", width="large")
def booking_dialog(r, approve=False):
    st.markdown(ui.res_card_html(r, review=approve), unsafe_allow_html=True)
    if r.get("details"):
        st.markdown("**📝 Notes**")
        st.write(r["details"])
    if r.get("source_file"):
        st.caption(f"Source: {r['source_file']}")
    st.markdown("**✏️ Edit**")
    edit_form(r, approve=approve)
    if other_trips and not approve:
        st.markdown("**➡️ Move to another trip**")
        c1, c2 = st.columns([3, 1])
        target = c1.selectbox("Move to trip", [t["id"] for t in other_trips],
                              format_func=lambda i: trip_names[i], key=f"mvsel_{r['id']}",
                              label_visibility="collapsed")
        if c2.button("Move", key=f"mv_{r['id']}", use_container_width=True):
            core.move_reservation(r["id"], target)
            done(f"➡️ Moved to {trip_names[target]}")


def booking_card(r, prefix=""):
    """One booking card with a small ⋯ menu. 'prefix' keeps keys unique when
    the same booking appears twice on a page (e.g. a hotel today and tomorrow)."""
    rid = r["id"]
    with st.container(key=f"res_{ui.type_of(r)}_{prefix}{rid}"):
        c1, c2 = st.columns([12, 1])
        c1.markdown(ui.res_card_html(r), unsafe_allow_html=True)
        with c2.popover("⋯", use_container_width=True):
            if st.button("✏️ Edit · details", key=f"ed_{prefix}{rid}", use_container_width=True):
                booking_dialog(r)
            if st.button("🗑️ Delete", key=f"del_{prefix}{rid}", use_container_width=True):
                core.delete_reservation(rid)
                done("🗑️ Booking deleted")


def pending_card(r):
    rid = r["id"]
    with st.container(key=f"pend_{rid}"):
        st.markdown(ui.res_card_html(r, review=True), unsafe_allow_html=True)
        if r.get("source_file"):
            st.caption(f"Source: {r['source_file']}")
        b1, b2, b3, _ = st.columns([1, 1, 1, 2])
        if b1.button("✅ Approve", key=f"ap_{rid}", use_container_width=True):
            core.approve_reservation(rid)
            done("✅ Booking approved")
        if b2.button("✏️ Edit", key=f"pe_{rid}", use_container_width=True):
            booking_dialog(r, approve=True)
        if b3.button("🗑️ Delete", key=f"pdel_{rid}", use_container_width=True):
            core.delete_reservation(rid)
            done("🗑️ Booking deleted")


def trip_tiles(rows):
    """Summary tiles: trip status, next booking, nights without a hotel."""
    now = core.now_local()
    today = now.date()
    dated = [r for r in rows if core.parse_date(r.get("start_date"))]
    tiles = []
    if dated:
        first = min(core.parse_date(r["start_date"]) for r in dated)
        last = max(core.parse_date(r.get("end_date")) or core.parse_date(r["start_date"])
                   for r in dated)
        if today < first:
            n = (first - today).days
            tiles.append(("flight_takeoff", "Trip starts in", f"{n} day" + ("" if n == 1 else "s")))
        elif today <= last:
            tiles.append(("public", "Trip in progress",
                          f"Day {(today - first).days + 1} of {(last - first).days + 1}"))
        else:
            tiles.append(("task_alt", "Trip finished", f"{(today - last).days} day(s) ago"))

    upcoming = []
    for r in dated:
        d = core.parse_date(r["start_date"])
        t = core.parse_time(r.get("start_time"))
        if t:
            when = datetime.combine(d, t)
            if when > now:
                upcoming.append((when, True, r))
        elif d >= today:
            upcoming.append((datetime.combine(d, time(23, 59)), False, r))
    if upcoming:
        when, timed, r = min(upcoming, key=lambda x: x[0])
        if timed:
            mins = int((when - now).total_seconds() // 60)
            days, rest = divmod(mins, 1440)
            hours, minutes = divmod(rest, 60)
            left = f"in {days} d {hours} h" if days else f"in {hours} h {minutes} min"
        else:
            left = "today" if when.date() == today else f"on {when:%a %d %b}"
        tiles.append(("schedule", f"Next up · {left}", f"{icon_for(r)} {r.get('title') or 'Reservation'}"))
    else:
        tiles.append(("schedule", "Next up", "Nothing upcoming"))

    facts = core.trip_facts(rows)
    if facts:
        nights = facts.get("nights_without_accommodation") or []
        tiles.append(("hotel", "Nights without a hotel",
                      f"{len(nights)} ⚠️" if nights else "0 ✅"))
    ui.stat_tiles(tiles)


def weather_line(day, places, today):
    """Weather for a day in the itinerary (day = 'YYYY-MM-DD')."""
    p = places.get(day)
    d = core.parse_date(day)
    if not p or not d or not (today <= d <= today + timedelta(days=15)):
        return None
    fc = forecast_for(round(p[0], 2), round(p[1], 2)).get(day)
    if not fc or fc.get("tmax") is None or fc.get("tmin") is None:
        return None
    rain = f" · 💧 {fc['rain']}%" if fc.get("rain") is not None else ""
    return (f"{core.weather_icon(fc.get('code'))} {round(fc['tmax'])}° / "
            f"{round(fc['tmin'])}°C{rain} · {p[2]}")


def day_weather(day):
    """Weather for any day of the trip (also days without a booking)."""
    today = core.today_local()
    if not (today <= day <= today + timedelta(days=15)):
        return ""
    p = digest.place_for_day(rows, day)
    if not p:
        return ""
    fc = forecast_for(round(float(p["latitude"]), 2),
                      round(float(p["longitude"]), 2)).get(day.isoformat())
    if not fc or fc.get("tmax") is None or fc.get("tmin") is None:
        return ""
    place = (p.get("location") or "").split("→")[0].split("->")[0].strip()[:40]
    rain = f" · 💧 {fc['rain']}%" if fc.get("rain") is not None else ""
    return (f"{core.weather_icon(fc.get('code'))} {round(fc['tmax'])}° / "
            f"{round(fc['tmin'])}°C{rain} · {place}")


def globe_figure(df):
    line_hex, dot_hex = ui.PALETTE["c2"], ui.PALETTE["a1"]
    fig = go.Figure()
    if len(df) > 1:
        fig.add_trace(go.Scattergeo(lon=df["lon"], lat=df["lat"], mode="lines",
                                    line=dict(width=3, color=line_hex), hoverinfo="skip"))
    fig.add_trace(go.Scattergeo(
        lon=df["lon"], lat=df["lat"], mode="markers+text", text=df["num"],
        textfont=dict(color="white", size=11, family="Inter, sans-serif"),
        marker=dict(size=20, color=dot_hex, line=dict(width=2, color="white")),
        customdata=df["label"] + "<br>" + df["when"] + "<br>" + df["where"],
        hovertemplate="%{customdata}<extra></extra>"))
    lon0, lat0 = float(df["lon"].mean()), float(df["lat"].mean())
    if DARK:
        land, ocean, border, grid = "#1E293B", "#0B1220", "#334155", "rgba(148,163,184,.15)"
    else:
        land, ocean, border, grid = "#E8F5F1", "#D6ECF8", "#B6C6D4", "rgba(100,116,139,.18)"
    fig.update_geos(projection_type="orthographic",
                    projection_rotation=dict(lon=lon0, lat=lat0, roll=0),
                    showland=True, landcolor=land, showocean=True, oceancolor=ocean,
                    showcountries=True, countrycolor=border, showcoastlines=True,
                    coastlinecolor=border, showlakes=False, showframe=False,
                    bgcolor="rgba(0,0,0,0)",
                    lataxis_showgrid=True, lataxis_gridcolor=grid,
                    lonaxis_showgrid=True, lonaxis_gridcolor=grid)
    fig.frames = [go.Frame(name=str(k), layout=dict(geo=dict(projection=dict(rotation=dict(
        lon=((lon0 + k * 5 + 180) % 360) - 180, lat=lat0, roll=0))))) for k in range(1, 73)]
    btn_bg = "#111A2E" if DARK else "#FFFFFF"
    fig.update_layout(
        height=560, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        updatemenus=[dict(
            type="buttons", direction="left", x=0.02, y=0.03, xanchor="left", yanchor="bottom",
            bgcolor=btn_bg, bordercolor=border, font=dict(color="#E2E8F0" if DARK else "#334155"),
            buttons=[
                dict(label="▶ Spin", method="animate",
                     args=[None, dict(frame=dict(duration=50, redraw=True),
                                      transition=dict(duration=0), fromcurrent=True,
                                      mode="immediate")]),
                dict(label="⏸ Stop", method="animate",
                     args=[[None], dict(frame=dict(duration=0, redraw=False),
                                        transition=dict(duration=0), mode="immediate")])])])
    return fig


def trip_strip():
    """Slim coloured bar with the trip name, shown at the top of each page."""
    first, last = digest.trip_window(rows)
    dates = f"{first:%a %d %b} → {last:%a %d %b %Y}" if first else "No dates yet"
    extra = f" · 📥 {len(pending)} to review" if pending else ""
    st.markdown(f'<div class="strip"><span class="strip-title">✈️ {ui.esc(trip["name"])}</span>'
                f'<span class="strip-sub">{ui.esc(dates + extra)}</span></div>',
                unsafe_allow_html=True)


# ============================================================
#  SETTINGS PANELS (each one updates on its own)
# ============================================================
@st.fragment
def cover_photo_controls(trip, places):
    tid = trip["id"]
    st.caption("A photo of your destination at the top of the Today page (free, from Wikipedia).")
    default = extras.city_of(extras.main_destination(places)) if places else ""
    query = st.text_input("Place", value=default, key=f"cover_q_{tid}",
                          placeholder="e.g. Paris")
    results_key = f"cover_results_{tid}"
    if st.button("🔍 Find photos", key=f"cover_find_{tid}"):
        try:
            with st.spinner("Searching for photos…"):
                st.session_state[results_key] = extras.find_cover_photos(query)
            if not st.session_state[results_key]:
                st.info("No photos found. Try another place name, e.g. 'Paris skyline'.")
        except Exception as e:
            st.error(f"Couldn't search for photos: {e}")
    found = st.session_state.get(results_key, [])
    if found:
        cols = st.columns(3)
        for i, url in enumerate(found):
            with cols[i % 3]:
                st.image(url)
                if st.button("✅ Use this", key=f"cover_use_{tid}_{i}", use_container_width=True):
                    try:
                        extras.set_trip_cover(tid, url)
                    except Exception as e:
                        st.error(f"Couldn't save the photo: {e}")
                    else:
                        st.session_state.pop(results_key, None)
                        done("🖼️ Cover photo updated")
    link = st.text_input("…or paste an image link", key=f"cover_link_{tid}",
                         placeholder="https://…")
    c1, c2, _ = st.columns([1, 1, 3])
    if c1.button("Use link", key=f"cover_link_btn_{tid}", disabled=not link.strip(),
                 use_container_width=True):
        try:
            extras.set_trip_cover(tid, link)
        except Exception as e:
            st.error(str(e))
        else:
            done("🖼️ Cover photo updated")
    if trip.get("cover_url") and c2.button("Remove photo", key=f"cover_rm_{tid}",
                                           use_container_width=True):
        extras.set_trip_cover(tid, None)
        done("🖼️ Cover photo removed")


@st.fragment
def digest_panel(trip, rows, n_pending):
    digest.controls(trip, rows, n_pending)


@st.fragment
def backup_panel():
    st.caption("Downloads every trip and reservation as an Excel file. "
               "Do this before each trip and keep it somewhere safe (e.g. Google Drive).")
    if st.button("Prepare backup file"):
        with st.spinner("Collecting your data…"):
            st.session_state.backup = core.export_backup_excel()
    if "backup" in st.session_state:
        st.download_button(
            "⬇️ Download backup (.xlsx)", st.session_state.backup,
            file_name=f"travel-backup-{core.today_local().isoformat()}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


# ============================================================
#  SIDEBAR: dark mode + choose / create trips
# ============================================================
trips = core.load_trips()
trip_names = {t["id"]: t["name"] for t in trips}
trip = None

# A trip chosen by an action in the last run (new trip / deleted trip)
_next = st.session_state.pop("_next_trip", None)
if _next == "reset":
    st.session_state.pop("trip_select", None)
elif _next is not None:
    st.session_state.trip_select = _next

with st.sidebar:
    ui.sidebar_brand()
    st.toggle(":material/dark_mode: Dark mode", key="dark_mode")
    if st.session_state.dark_mode:
        st.query_params["mode"] = "dark"
    elif "mode" in st.query_params:
        del st.query_params["mode"]

    if trips:
        ids = [t["id"] for t in trips]
        if st.session_state.get("trip_select") not in ids:
            qp = st.query_params.get("trip", "")
            st.session_state.trip_select = int(qp) if qp.isdigit() and int(qp) in ids else ids[0]
        trip_id = st.selectbox(":material/luggage: Current trip", ids, key="trip_select",
                               format_func=lambda i: trip_names[i])
        st.query_params["trip"] = str(trip_id)
        trip = next(t for t in trips if t["id"] == trip_id)
        st.caption("🔗 The link in your address bar opens this trip directly. "
                   "Photo, digest, backup and more are on the ⚙️ Settings page.")

    with st.expander(":material/add_circle: Create a new trip", expanded=not trips):
        with st.form("new_trip", clear_on_submit=True):
            new_name = st.text_input("Trip name", placeholder="e.g. Paris Summer 2025")
            if st.form_submit_button("Create trip", type="primary"):
                if new_name.strip():
                    new_trip = core.create_trip(new_name.strip())
                    st.session_state["_next_trip"] = new_trip["id"]
                    done(f"🧳 Trip '{new_name.strip()}' created")
                else:
                    st.error("Please type a name.")

if not trip:
    ui.hero("Travel Organizer", "All your bookings, organized day by day.")
    ui.empty("luggage", "Create your first trip",
             "Use the sidebar on the left (on a phone, tap the > arrow at the top-left).")
    st.stop()

trip_id = trip["id"]
all_rows = cached_rows(trip_id)
pending = [r for r in all_rows if r.get("status") == core.PENDING]
rows = [r for r in all_rows if r.get("status") != core.PENDING]
other_trips = [t for t in trips if t["id"] != trip_id]
trip_place_list = core.trip_places(rows)


# ============================================================
#  PAGE: 🏠 TODAY
# ============================================================
def hero_for_trip():
    first_day, last_day = digest.trip_window(rows)
    chips, progress = [], None
    if first_day:
        subtitle = f"{first_day:%a %d %b} → {last_day:%a %d %b %Y}"
        n_days = (last_day - first_day).days + 1
        chips.append(f"🗓️ {n_days} day" + ("" if n_days == 1 else "s"))
        today_now = core.today_local()
        if today_now < first_day:
            left_days = (first_day - today_now).days
            progress = (0, f"⏳ {left_days} day" + ("" if left_days == 1 else "s") + " to go")
        elif today_now <= last_day:
            done_days = (today_now - first_day).days + 1
            progress = (done_days / n_days * 100, f"🌍 Day {done_days} of {n_days}")
        else:
            progress = (100, "🎉 Trip complete")
    else:
        subtitle = "No dates yet. Add your first booking to get started."
    chips.append(f"🧾 {len(rows)} booking" + ("" if len(rows) == 1 else "s"))
    if trip_place_list:
        names = [p["label"].split(",")[0][:22] for p in trip_place_list[:3]]
        chips.append("📍 " + " · ".join(names) + (" …" if len(trip_place_list) > 3 else ""))
    if pending:
        chips.append(f"📥 {len(pending)} to review")
    if trip.get("digest_enabled"):
        chips.append("📨 Morning digest on")
    ui.hero(trip["name"], subtitle, chips, progress, cover=trip.get("cover_url"))


def show_day(day, label, prefix):
    """One day on the Today page: bookings, check-outs and where you sleep."""
    todays, ending, staying = digest._groups(rows, day)
    w = day_weather(day)
    ui.day_header(day, f"{label} · {w}" if w else label, is_today=(day == core.today_local()))
    if not (todays or ending or staying):
        with st.container(border=True):
            st.markdown("🌴 **Nothing booked.** A free day to explore!")
            if st.button("🎯 Find things to do", key=f"free_{prefix}"):
                st.session_state.tool = THINGS_TO_DO
                st.switch_page(PAGE_ASSIST)
        return
    for r in todays:
        booking_card(r, prefix)
    if ending:
        st.caption("🧳 Check-out")
        for r in ending:
            booking_card(r, prefix + "end")
    if staying:
        st.caption("🛏️ Staying tonight")
        for r in staying:
            booking_card(r, prefix + "stay")


def page_today():
    hero_for_trip()
    if pending:
        with st.container(border=True):
            c1, c2 = st.columns([3, 1], vertical_alignment="center")
            c1.markdown(f"📥 **{len(pending)} emailed booking(s)** are waiting for your review.")
            c2.page_link(PAGE_ITIN, label="Review now", icon=":material/arrow_forward:")
    if not rows:
        ui.empty("luggage", "Let's plan this trip",
                 "Add your first booking: upload a confirmation, paste an email or type it in.")
        st.page_link(PAGE_ADD, label="Add a booking", icon=":material/add_circle:")
        return

    trip_tiles(rows)
    today = core.today_local()
    first, last = digest.trip_window(rows)
    if first and first <= today <= last:
        show_day(today, "Today", "t0_")
        if today + timedelta(days=1) <= last:
            show_day(today + timedelta(days=1), "Tomorrow", "t1_")
    elif first and today < first:
        show_day(first, "First day of your trip", "f0_")
    elif first:
        ui.empty("celebration", "Trip complete 🎉",
                 "Welcome home! See your numbers and badges on the Stats page.")
        st.page_link(PAGE_STATS, label="See trip stats", icon=":material/insights:")
    else:
        st.info("Your bookings don't have dates yet. Add dates in the Itinerary (tap ⋯ → Edit).")

    ui.section("Quick actions", "", "bolt")
    q = st.columns(4)
    q[0].page_link(PAGE_ADD, label="Add a booking", icon=":material/add_circle:")
    q[1].page_link(PAGE_ASSIST, label="Ask Claude", icon=":material/forum:")
    q[2].page_link(PAGE_MAP, label="See the map", icon=":material/map:")
    q[3].page_link(PAGE_ITIN, label="Full itinerary", icon=":material/event_note:")
    st.caption(f"Times use the {core.local_tz()} time zone for the countdown. Booking times are "
               "local to each place.")


# ============================================================
#  PAGE: 📅 ITINERARY
# ============================================================
@st.fragment
def itinerary_days(rows):
    """Search, jump to a day, hide past days (only this part updates)."""
    today = core.today_local()
    today_str = today.isoformat()
    all_days = sorted({str(r.get("start_date") or "Undated")[:10] for r in rows},
                      key=lambda d: (d == "Undated", d))
    day_options = ["All days"] + all_days
    if st.session_state.get("itin_day") not in day_options:
        st.session_state.itin_day = "All days"

    def day_label(d):
        if d in ("All days", "Undated"):
            return "📅 All days" if d == "All days" else "📌 No date"
        p = core.parse_date(d)
        return f"{p:%a %d %b}" + (" (today)" if p == today else "")

    c1, c2, c3 = st.columns([3, 2, 1], vertical_alignment="center")
    search = c1.text_input("Search", key="itin_search", label_visibility="collapsed",
                           placeholder="🔍 Search bookings, places, confirmation numbers…")
    pick = c2.selectbox("Jump to day", day_options, key="itin_day", format_func=day_label,
                        label_visibility="collapsed")
    hide_past = c3.toggle("Hide past", key="hide_past")

    q = search.strip().lower()
    places = core.day_places(rows)
    groups = {}
    for r in rows:
        day = str(r.get("start_date") or "Undated")[:10]
        if pick != "All days" and day != pick:
            continue
        if hide_past and day != "Undated" and day < today_str:
            continue
        if q:
            text = " ".join(str(r.get(f) or "") for f in
                            ("title", "location", "provider", "confirmation_number",
                             "details", "type")).lower()
            if q not in text:
                continue
        groups.setdefault(day, []).append(r)

    if not groups:
        st.info("No bookings match. Try another search or day.")
        return
    far_days = False
    for day in sorted(groups, key=lambda d: (d == "Undated", d)):
        d = core.parse_date(day) if day != "Undated" else None
        w = weather_line(day, places, today) if d else None
        if d and not w and d > today + timedelta(days=15):
            far_days = True
        n = len(groups[day])
        count = f"{n} booking" + ("" if n == 1 else "s")
        ui.day_header(d, f"{w} · {count}" if w else count, is_today=(d == today))
        for r in groups[day]:
            booking_card(r)
    if far_days:
        st.caption("☀️ Weather forecasts appear about 2 weeks before each day.")


def page_itinerary():
    trip_strip()
    if pending:
        ui.section("Needs your review",
                   f"{len(pending)} booking(s) from emails. They stay out of the itinerary, "
                   "calendar, map and PDF until you approve them.", "mark_email_unread")
        if st.button("✅ Approve all", key="approve_all", type="primary"):
            core.approve_all(trip_id)
            done(f"✅ {len(pending)} booking(s) approved")
        for r in pending:
            pending_card(r)
        st.divider()

    if not rows:
        ui.empty("luggage", "Your itinerary is empty",
                 "Add a booking, or forward a confirmation email.")
        st.page_link(PAGE_ADD, label="Add a booking", icon=":material/add_circle:")
        return

    ui.section("Itinerary", "Tap ⋯ on a booking to edit, move or delete it.", "event_note")
    rows_json = json.dumps(rows, default=str, sort_keys=True)
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1.popover("ℹ️ Add to my calendar app"):
        st.markdown(CALENDAR_HELP)
    c2.download_button("📆 Calendar (.ics)", data=ics_for(trip["name"], rows_json),
                       file_name=f"{trip['email_code']}.ics", mime="text/calendar",
                       use_container_width=True)
    try:
        c3.download_button("🖨️ Printable PDF", data=pdf_for(trip["name"], rows_json),
                           file_name=f"{trip['email_code']}-itinerary.pdf",
                           mime="application/pdf", use_container_width=True)
    except Exception as e:
        c3.caption(f"PDF not available: {e}")
    itinerary_days(rows)


# ============================================================
#  PAGE: ➕ ADD
# ============================================================
@st.fragment
def add_panel():
    with st.container(border=True):
        files = st.file_uploader("📄 Drop booking files here (PDF, Word, text or .eml email)",
                                 type=["pdf", "docx", "txt", "eml"], accept_multiple_files=True)
        pasted = st.text_area("📋 …or paste the text of a confirmation", height=120,
                              placeholder="Paste a confirmation email or booking details here")
        go_read = st.button("🤖 Read with Claude", type="primary")
    if go_read:
        if not files and not pasted.strip():
            st.warning("Please add a file or paste some text first.")
        else:
            found, sources, meter = [], [], []
            with st.spinner("Claude is reading your documents…"):
                for f in files or []:
                    try:
                        found += core.extract_reservations(
                            core.file_to_blocks(f.name, f.getvalue()), meter=meter)
                        sources.append(f.name)
                    except Exception as e:
                        st.error(f"Could not read {f.name}: {e}")
                if pasted.strip():
                    try:
                        found += core.extract_reservations([core.text_block(pasted)], meter=meter)
                        sources.append("pasted text")
                    except Exception as e:
                        st.error(f"Could not read pasted text: {e}")
            if found:
                df = pd.DataFrame(found).reindex(columns=core.FIELDS).fillna("").astype(str)
                st.session_state.review_table = df
                st.session_state.review_source = ", ".join(sources)
                st.session_state.review_trip = trip_id
                st.session_state.review_cost = core.meter_summary(meter)
            else:
                st.warning("Claude didn't find any bookings in that content.")
                if meter:
                    st.caption("💰 " + core.meter_summary(meter))

    if "review_table" in st.session_state:
        target_trip = st.session_state.get("review_trip", trip_id)
        ui.section(f"Check these, then save to {trip_names.get(target_trip, trip['name'])}",
                   "Something wrong? Open 'Fix or remove details' below the cards.", "fact_check")
        if st.session_state.get("review_cost"):
            st.caption("💰 Reading cost: " + st.session_state.review_cost)
        cards = st.container()
        with st.expander("✏️ Fix or remove details"):
            st.caption("Click a cell to change it. Dates look like 2025-07-14, times like 14:30. "
                       "To remove a booking, select its row and press Delete.")
            edited = st.data_editor(st.session_state.review_table, num_rows="dynamic",
                                    key="editor", hide_index=True)
        records = [r for r in edited.to_dict("records")
                   if str(r.get("title") or "").strip() or str(r.get("start_date") or "").strip()]
        with cards:
            for i, rec in enumerate(records):
                with st.container(key=f"res_{ui.type_of(rec)}_new{i}"):
                    st.markdown(ui.res_card_html(rec), unsafe_allow_html=True)
        c1, c2, _ = st.columns([1, 1, 2])
        if c1.button(f"💾 Save {len(records)} booking(s)", type="primary",
                     disabled=not records, use_container_width=True):
            try:
                with st.spinner("Saving and finding map locations…"):
                    res = core.save_reservations(records, st.session_state.review_source,
                                                 target_trip)
            except Exception as e:
                st.error(f"Save failed: {e}")
            else:
                for k in ("review_table", "review_cost"):
                    st.session_state.pop(k, None)
                done(saved_message(res), balloons=res["added"] > 0)
        if c2.button("✖️ Discard", use_container_width=True):
            for k in ("review_table", "review_cost"):
                st.session_state.pop(k, None)
            st.rerun(scope="fragment")

    with st.expander("✍️ Type a booking in yourself"):
        with st.form("manual_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            m_type = c1.selectbox("Type", list(core.TYPE_ICONS.keys()))
            m_title = c2.text_input("Title *", placeholder="e.g. Flight BA 117 London → New York")
            c3, c4, c5, c6 = st.columns(4)
            m_sd = c3.date_input("Start date *", value=None)
            m_st = c4.time_input("Start time", value=None)
            m_ed = c5.date_input("End date", value=None)
            m_et = c6.time_input("End time", value=None)
            c7, c8, c9 = st.columns(3)
            m_loc = c7.text_input("Location", placeholder="e.g. Eiffel Tower, Paris")
            m_prov = c8.text_input("Provider")
            m_conf = c9.text_input("Confirmation #")
            m_det = st.text_area("Details (tip: include the price, e.g. 'Total INR 12,500')")
            submitted = st.form_submit_button("➕ Add booking", type="primary")
        if submitted:
            if not m_title or not m_sd:
                st.error("Title and start date are required.")
            else:
                try:
                    res = core.save_reservations([{
                        "type": m_type, "title": m_title, "start_date": m_sd.isoformat(),
                        "start_time": m_st.strftime("%H:%M") if m_st else None,
                        "end_date": m_ed.isoformat() if m_ed else None,
                        "end_time": m_et.strftime("%H:%M") if m_et else None,
                        "location": m_loc, "provider": m_prov,
                        "confirmation_number": m_conf, "details": m_det,
                    }], "manual entry", trip_id)
                except Exception as e:
                    st.error(f"Save failed: {e}")
                else:
                    done(saved_message(res), balloons=res["added"] > 0)


def forward_box():
    address = core.trip_address(trip["email_code"])
    with st.container(border=True):
        st.markdown("**📧 Or forward confirmation emails to:**")
        if not address:
            st.warning("Email forwarding isn't set up yet. Add EMAIL_ADDRESS and "
                       "EMAIL_APP_PASSWORD to the app's Secrets.")
            return
        st.code(address, language=None)
        st.caption("Forwarded bookings appear in the Itinerary for review. The inbox is checked "
                   "whenever someone opens the app (at most every 5 minutes).")
        if st.session_state.get("_inbox_error"):
            st.error(f"Couldn't check the inbox: {st.session_state['_inbox_error']}")
        if st.button("🔄 Check for new emails now"):
            with st.spinner("Reading new emails… (about 10–30 seconds per email)"):
                try:
                    res = core.check_inbox(max_emails=10, days=60)
                except Exception as e:
                    st.error(f"Couldn't check the inbox: {e}")
                else:
                    processed = res["processed"]
                    if processed:
                        with_bookings = sum(1 for p in processed
                                            if p["status"].startswith("saved"))
                        done(f"📧 Read {len(processed)} new email(s), "
                             f"{with_bookings} with bookings")
                    else:
                        st.info("No new emails.")


def page_add():
    trip_strip()
    ui.section("Add bookings", f"New bookings go into {trip['name']}. Duplicates are updated "
                               "instead of copied.", "add_circle")
    add_panel()
    forward_box()


# ============================================================
#  PAGE: 🗺️ MAP
# ============================================================
def pick_zoom(spread):
    for limit, zoom in [(100, 1), (40, 2), (15, 3), (5, 5), (1, 7)]:
        if spread > limit:
            return zoom
    return 10


@st.fragment
def map_panel(rows):
    missing = [r for r in rows if r.get("location") and r.get("latitude") is None]
    if missing:
        st.info(f"{len(missing)} booking(s) don't have map positions yet.")
        if st.button("📍 Find map locations", type="primary"):
            with st.spinner("Asking Claude where these places are…"):
                try:
                    n = core.update_missing_coordinates(trip_id)
                except Exception as e:
                    st.error(f"Could not find locations: {e}")
                else:
                    done(f"📍 Found {n} location(s)")

    points = [r for r in rows if r.get("latitude") is not None and r.get("longitude") is not None]
    if not points:
        ui.empty("travel_explore", "Nothing on the map yet",
                 "Add bookings with a location to see your route.")
        return
    df = pd.DataFrame([{
        "num": str(i + 1),
        "lat": float(r["latitude"]), "lon": float(r["longitude"]),
        "label": f"{icon_for(r)} {r.get('title') or ''}",
        "when": f"{r.get('start_date') or ''} {r.get('start_time') or ''}".strip(),
        "where": r.get("location") or "",
    } for i, r in enumerate(points)])

    view_mode = st.radio("View", ["🗺️ Map", "🌍 Globe"], horizontal=True,
                         key="map_view", label_visibility="collapsed")
    if view_mode == "🌍 Globe":
        show_chart(globe_figure(df), "globe")
        st.caption("Drag to turn the globe · press ▶ Spin for a full turn · "
                   "numbers = order of travel.")
    else:
        view_3d = st.toggle(":material/3d_rotation: 3D view", value=True, key="map3d")
        layers = []
        if len(df) > 1:
            segments = pd.DataFrame([{
                "start": [df.lon[i], df.lat[i]], "end": [df.lon[i + 1], df.lat[i + 1]]}
                for i in range(len(df) - 1)])
            if view_3d:
                layers.append(pdk.Layer("ArcLayer", data=segments,
                                        get_source_position="start", get_target_position="end",
                                        get_source_color=ui.MAP_LINE,
                                        get_target_color=ui.MAP_DOT, get_width=5))
            else:
                layers.append(pdk.Layer("LineLayer", data=segments,
                                        get_source_position="start", get_target_position="end",
                                        get_color=ui.MAP_LINE, get_width=4))
        layers.append(pdk.Layer("ScatterplotLayer", data=df, get_position="[lon, lat]",
                                get_fill_color=ui.MAP_DOT, get_radius=30000,
                                radius_min_pixels=11, radius_max_pixels=28, pickable=True,
                                stroked=True, get_line_color=[255, 255, 255],
                                line_width_min_pixels=2))
        layers.append(pdk.Layer("TextLayer", data=df, get_position="[lon, lat]",
                                get_text="num", get_size=13, get_color=[255, 255, 255, 255]))
        spread = max(df.lat.max() - df.lat.min(), df.lon.max() - df.lon.min())
        view = pdk.ViewState(latitude=float(df.lat.mean()), longitude=float(df.lon.mean()),
                             zoom=pick_zoom(spread), pitch=45 if view_3d else 0,
                             bearing=-12 if view_3d else 0)
        st.pydeck_chart(pdk.Deck(map_style="dark" if DARK else None,
                                 initial_view_state=view, layers=layers,
                                 tooltip={"text": "{num}. {label}\n{when}\n{where}"}))
        st.caption("Numbers = order of travel. Drag with two fingers (or right-click and "
                   "drag) to tilt and turn the map. Positions are approximate.")
    st.dataframe(df[["num", "when", "label", "where"]].rename(
        columns={"num": "Stop", "when": "When", "label": "What", "where": "Where"}),
        hide_index=True)


def page_map():
    trip_strip()
    ui.section("Your route", "Stops in travel order. Tap a stop for details.", "map")
    map_panel(rows)


# ============================================================
#  PAGE: 🤖 ASSISTANT (chat + tools)
# ============================================================
CHAT = "💬 Chat"
TOOLS = {
    "🗓️ Fill the gaps": ("gaps", "Finds free time in your schedule and suggests things to do nearby."),
    "🎯 Things to do": ("activities", "All activity ideas around a place in your trip. "
                                      "Add any of them to your itinerary with one click."),
    "🧳 Packing list": ("packing", "A packing list based on your destinations, dates and activities."),
    "⚠️ Health check": ("health", "Flags tight connections, missing hotel nights, timing problems "
                                  "and passport/visa reminders."),
    "💰 Cost summary": ("cost", "Totals the prices found in your bookings, by category."),
    "🌍 Local phrases": ("phrases", "Useful phrases for each country you visit, with pronunciation."),
}
THINGS_TO_DO = "🎯 Things to do"
ACTIVITY_ICONS = {"sightseeing": "🏛️", "food": "🍜", "nature": "🌳", "culture": "🎭",
                  "shopping": "🛍️", "nightlife": "🌃", "family": "👨‍👩‍👧", "adventure": "🧗",
                  "relaxation": "🧘"}
ALL_PLACES = "🌍 All places in my trip"
OTHER_PLACE = "✏️ Type another place…"
QUICK_QUESTIONS = ["📝 Summarize my trip", "📅 What's on tomorrow?", "⚠️ Any problems in my plan?"]


def place_label(p):
    f, l = p["first"], p["last"]
    if f and l and f != l:
        return f"{p['label']} ({f:%d %b} – {l:%d %b})"
    if f:
        return f"{p['label']} ({f:%d %b})"
    return p["label"]


def open_things_to_do(label):
    """Button callback: switch to 'Things to do' with a place pre-selected."""
    st.session_state.tool = THINGS_TO_DO
    st.session_state.in_place = label


def show_activities(items, store_key):
    if not items:
        st.info("No suggestions came back. Try Regenerate, or choose a specific place.")
        return
    cats = sorted({str(i.get("category") or "other").lower() for i in items})
    picked = st.multiselect("Show categories", cats, default=cats, key=f"cats_{store_key}")
    for n, a in enumerate(items):
        cat = str(a.get("category") or "other").lower()
        if cat not in picked:
            continue
        name = str(a.get("name") or "Activity")
        sdate = core.parse_date(a.get("suggested_date"))
        with st.container(key=f"act_{n}"):
            st.markdown(ui.activity_html(a, ACTIVITY_ICONS.get(cat, "📌"), cat, sdate),
                        unsafe_allow_html=True)
            query = quote_plus(f"{name}, {a.get('address') or a.get('place') or ''}")
            st.link_button("🗺️ Open in Google Maps",
                           f"https://www.google.com/maps/search/?api=1&query={query}")
            with st.expander("➕ Add to my itinerary"):
                with st.form(f"add_act_{store_key}_{n}"):
                    c1, c2 = st.columns(2)
                    a_date = c1.date_input("Date", value=sdate, format="YYYY-MM-DD",
                                           key=f"ad_date_{store_key}_{n}")
                    a_time = c2.time_input("Start time (optional)", value=None,
                                           key=f"ad_time_{store_key}_{n}")
                    submitted = st.form_submit_button("➕ Add", type="primary")
                if submitted:
                    if not a_date:
                        st.error("Please pick a date.")
                        continue
                    end_date = end_time = None
                    try:
                        hours = float(a.get("duration_hours") or 0)
                    except (TypeError, ValueError):
                        hours = 0
                    if a_time and hours > 0:
                        end = datetime.combine(a_date, a_time) + timedelta(hours=hours)
                        end_time = end.strftime("%H:%M")
                        if end.date() != a_date:
                            end_date = end.date().isoformat()
                    details = " ".join(str(x) for x in [
                        a.get("description"),
                        f"Cost: {a['approx_cost']}." if a.get("approx_cost") else "",
                        f"Best time: {a['best_time']}." if a.get("best_time") else "",
                        "Book ahead!" if a.get("book_ahead") is True else "",
                        f"Tip: {a['tip']}" if a.get("tip") else "",
                        "(Suggested by Claude - check opening hours.)"] if x)
                    try:
                        res = core.save_reservations([{
                            "type": "restaurant" if cat == "food" else "activity",
                            "title": name, "start_date": a_date.isoformat(),
                            "start_time": a_time.strftime("%H:%M") if a_time else None,
                            "end_date": end_date, "end_time": end_time,
                            "location": a.get("address") or a.get("place"),
                            "provider": None, "confirmation_number": None,
                            "details": details}], "Trip Assistant suggestion", trip_id)
                    except Exception as e:
                        st.error(f"Could not add: {e}")
                    else:
                        if res["added"]:
                            done(f"🎉 '{name}' added to your itinerary", balloons=True)
                        elif res["skipped"]:
                            st.info("This is already in your itinerary.")
                        else:
                            done("✅ Updated the existing entry")


def chat_view():
    chats = st.session_state.setdefault("chats", {})
    history = chats.setdefault(trip_id, [])
    if history and st.button("🧹 Clear chat"):
        chats[trip_id] = []
        st.rerun()

    quick = None
    intro = st.empty()
    if not history:
        with intro.container():
            ui.empty("forum", "Ask me anything about this trip",
                     "Claude can see all confirmed bookings. Type below, or tap a question.")
            qcols = st.columns(len(QUICK_QUESTIONS))
            for col, q in zip(qcols, QUICK_QUESTIONS):
                if col.button(q, key=f"quick_{q}", use_container_width=True):
                    quick = q[2:].strip()

    for m in history:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    question = st.chat_input("Ask Claude about this trip…") or quick
    if question:
        intro.empty()
        history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        system_prompt = (
            "You are a friendly, helpful travel assistant inside a travel organizer app.\n"
            + core.trip_context(trip["name"], rows)
            + "Use them to answer accurately. Point out conflicts, tight connections or missing "
              "hotel nights if you notice them. You may also give general travel advice.")
        with st.chat_message("assistant"):
            try:
                with core.claude().messages.stream(model=core.main_model(), max_tokens=2000,
                                                   system=system_prompt,
                                                   messages=history) as stream:
                    reply = st.write_stream(stream.text_stream)
                    final = stream.get_final_message()
                history.append({"role": "assistant", "content": reply})
                chat_meter = []
                core.record_usage(chat_meter, final.model, final.usage)
                st.caption("💰 " + core.meter_summary(chat_meter))
            except Exception as e:
                history.pop()
                st.error(f"Claude error: {e}")


def tool_view(choice):
    kind, description = TOOLS[choice]
    st.caption(description)

    inputs, store_key, ready = {}, kind, True
    if kind == "activities":
        choices = {place_label(p): p["label"] for p in trip_place_list}
        options = [ALL_PLACES] + list(choices) + [OTHER_PLACE]
        if st.session_state.get("in_place") not in options:
            st.session_state.in_place = ALL_PLACES
        sel = st.selectbox("Where?", options, key="in_place")
        if sel == OTHER_PLACE:
            place = st.text_input("Type a place", key="in_place_other",
                                  placeholder="e.g. Montmartre, Paris").strip()
            ready = bool(place)
        elif sel == ALL_PLACES:
            place = "all places"
        else:
            place = choices[sel]
        c1, c2 = st.columns(2)
        inputs["notes"] = c1.text_input("Your interests", key="in_act_int",
                                        placeholder="e.g. food, history, hidden gems")
        inputs["travellers"] = c2.text_input("Who is travelling?", key="in_act_trav",
                                             placeholder="e.g. 2 adults and a 6-year-old")
        c3, c4 = st.columns(2)
        inputs["budget"] = c3.select_slider("Budget", ["Low", "Medium", "High"],
                                            value="Medium", key="in_budget")
        inputs["count"] = c4.slider("How many ideas", 5, 20, 10, key="in_count",
                                    help="Fewer ideas = lower cost.")
        inputs["place"] = place or "all places"
        store_key = "activities:" + (place or "all places").lower()[:80]
    elif kind == "packing":
        inputs["travellers"] = st.text_input("Who is travelling?", key="in_trav",
                                             placeholder="e.g. 2 adults and a 6-year-old")
        inputs["notes"] = st.text_input("Anything else?", key="in_pack_notes",
                                        placeholder="e.g. trekking day, formal dinner, carry-on only")
    elif kind == "gaps":
        inputs["notes"] = st.text_input("Your interests", key="in_interests",
                                        placeholder="e.g. food, museums, beaches, kid-friendly")
    elif kind == "health":
        facts = core.trip_facts(rows)
        nights = facts.get("nights_without_accommodation") or []
        if nights:
            st.warning("🏨 Nights with no hotel booked (free check, no Claude): "
                       + ", ".join(nights))
        elif facts:
            st.success("🏨 Every night of the trip has accommodation or overnight travel.")
        inputs["passport"] = st.text_input("Passport country of the travellers", key="in_pass",
                                           placeholder="e.g. India")
    elif kind == "phrases":
        inputs["languages"] = st.text_input("Languages you already speak", key="in_lang",
                                            value="English")

    saved = cached_insights(trip_id).get(store_key)
    if st.button("🔄 Regenerate" if saved else "✨ Generate", type="primary",
                 disabled=not ready):
        with st.spinner("Claude is working on it… (about 20–60 seconds)"):
            meter = []
            try:
                content = core.run_insight(kind, trip["name"], rows, meter=meter, **inputs)
                core.save_insight(trip_id, store_key, content)
                cached_insights.clear()
                saved = {"content": content,
                         "updated_at": datetime.now(timezone.utc).isoformat()}
            except Exception as e:
                st.error(f"Claude error: {e}")
            if meter:
                st.session_state.setdefault("last_cost", {})[store_key] = \
                    core.meter_summary(meter)

    last_cost = st.session_state.get("last_cost", {}).get(store_key)
    if last_cost:
        st.info("💰 Last generation: " + last_cost)

    if saved:
        st.caption(f"Generated {(saved.get('updated_at') or '')[:16].replace('T', ' ')} UTC. "
                   "Changed your bookings since then? Click Regenerate.")
        if kind == "activities":
            try:
                items = json.loads(saved["content"] or "[]")
            except json.JSONDecodeError:
                items = []
            show_activities(items, store_key)
            st.caption("⚠️ Suggestions are from Claude's general knowledge. Check opening "
                       "hours and prices before you go.")
        elif kind == "cost":
            try:
                items = json.loads(saved["content"] or "[]")
            except json.JSONDecodeError:
                items = []
            df = pd.DataFrame(items).reindex(
                columns=["id", "item", "category", "amount", "currency", "note"])
            df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
            df = df.dropna(subset=["amount"])
            if df.empty:
                st.info("No prices found. Add prices to the booking details "
                        "(e.g. 'Total INR 12,500') and regenerate.")
            else:
                df["currency"] = df["currency"].fillna("?").astype(str).str.upper()
                df["category"] = df["category"].fillna("other")
                totals = df.groupby("currency")["amount"].sum()
                ui.stat_tiles([("payments", f"Total ({cur})", f"{total:,.2f}")
                               for cur, total in totals.items()])
                st.subheader("By category")
                st.dataframe(df.pivot_table(index="category", columns="currency",
                                            values="amount", aggfunc="sum", fill_value=0))
                st.subheader("Each booking")
                st.dataframe(df[["item", "category", "amount", "currency", "note"]],
                             hide_index=True)
                unpriced = len(rows) - df["id"].nunique()
                if unpriced > 0:
                    st.caption(f"{unpriced} booking(s) had no price in their details. "
                               "Different currencies are not converted.")
        else:
            with st.container(border=True):
                st.markdown(saved["content"])
            st.download_button("⬇️ Download as text file", saved["content"],
                               file_name=f"{trip['email_code']}-{kind}.txt",
                               mime="text/plain")
        if kind == "health":
            st.caption("⚠️ Always confirm visa and entry rules on the official "
                       "government website. They change often.")

    if kind == "gaps":
        st.divider()
        ui.section("Want to see all suggestions for an area?",
                   "Opens Things to do with that place selected. Then click ✨ Generate.",
                   "explore")
        buttons = [(place_label(p), f"🎯 All things to do in {p['label'][:40]}")
                   for p in trip_place_list]
        buttons.append((ALL_PLACES, "🌍 All things to do for the whole trip"))
        cols = st.columns(min(len(buttons), 3))
        for i, (label, text) in enumerate(buttons):
            cols[i % len(cols)].button(text, key=f"gap_more_{i}",
                                       on_click=open_things_to_do, args=(label,),
                                       use_container_width=True)


def page_assistant():
    trip_strip()
    ui.section("Assistant", "Chat with Claude, or use a smart tool. Tool results are saved, so "
                            "you only pay (a few cents) when you click Generate.", "auto_awesome")
    if not rows:
        ui.empty("smart_toy", "Nothing to work with yet", "Add (and approve) some bookings first.")
        return
    options = [CHAT] + list(TOOLS)
    if st.session_state.get("tool") not in options:
        st.session_state.tool = CHAT
    choice = st.radio("Choose", options, horizontal=True, key="tool",
                      label_visibility="collapsed")
    if choice == CHAT:
        chat.chat_view(trip, rows)
    else:
        tool_view(choice)


# ============================================================
#  PAGE: 📊 STATS
# ============================================================
def page_stats():
    trip_strip()
    ui.section("Trip stats", "Numbers, badges and charts for this trip.", "insights")
    if not rows:
        ui.empty("insights", "No stats yet", "Add (and approve) some bookings first.")
    else:
        s = extras.trip_stats(rows)
        ui.stat_tiles([
            ("calendar_month", "Days", f"{s['days']}"),
            ("confirmation_number", "Bookings", f"{s['bookings']}"),
            ("location_city", "Places", f"{s['places']}"),
            ("route", "Distance", f"{s['km']:,.0f} km"),
            ("hotel", "Hotel nights", f"{s['nights']}"),
        ])
        st.caption("Distance is measured in straight lines between your stops, so it's approximate.")

        earned = extras.badges(s)
        n_ok = sum(1 for b in earned if b[3])
        ui.section(f"Badges · {n_ok} of {len(earned)} earned",
                   "Collect them by planning more adventures.", "military_tech")
        ui.badge_grid(earned)

        ui.section("Charts", "", "bar_chart")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Bookings by type**")
            tdf = pd.DataFrame([{"type": t, "count": c} for t, c in s["types"].items()])
            fig = px.pie(tdf, names="type", values="count", hole=.55, color="type",
                         color_discrete_map=ui.TYPE_COLORS)
            fig.update_traces(textinfo="label+value",
                              marker=dict(line=dict(color="#0B1220" if DARK else "#FFFFFF",
                                                    width=2)))
            show_chart(style_fig(fig), "chart_types")
        with c2:
            st.markdown("**Bookings per day**")
            per_day = [{"day": str(r["start_date"])[:10], "type": ui.type_of(r)}
                       for r in rows if core.parse_date(r.get("start_date"))]
            if per_day:
                ddf = (pd.DataFrame(per_day).groupby(["day", "type"]).size()
                       .reset_index(name="count"))
                ddf["day"] = pd.to_datetime(ddf["day"])
                fig = px.bar(ddf, x="day", y="count", color="type",
                             color_discrete_map=ui.TYPE_COLORS)
                fig.update_layout(bargap=.35, barcornerradius=6)
                show_chart(style_fig(fig), "chart_days")
            else:
                st.caption("No dated bookings yet.")

        st.markdown("**Spending by category**")
        cost = cached_insights(trip_id).get("cost")
        try:
            items = json.loads(cost["content"] or "[]") if cost else []
        except (json.JSONDecodeError, TypeError):
            items = []
        sdf = pd.DataFrame(items).reindex(columns=["category", "amount", "currency"])
        sdf["amount"] = pd.to_numeric(sdf["amount"], errors="coerce")
        sdf = sdf.dropna(subset=["amount"])
        if sdf.empty:
            st.caption("💡 Run **💰 Cost summary** on the Assistant page to see your spending here.")
        else:
            sdf["category"] = sdf["category"].fillna("other")
            sdf["currency"] = sdf["currency"].fillna("?").astype(str).str.upper()
            sdf = sdf.groupby(["category", "currency"], as_index=False)["amount"].sum()
            fig = px.bar(sdf, x="category", y="amount", color="currency", barmode="group",
                         text_auto=".3s",
                         color_discrete_sequence=[ui.PALETTE["a1"], ui.PALETTE["c2"],
                                                  "#8B5CF6", "#F59E0B"])
            fig.update_layout(bargap=.35, barcornerradius=6)
            show_chart(style_fig(fig), "chart_cost")

    life = lifetime_stats()
    if life["bookings"]:
        ui.section("All your trips", "Totals across every trip in the app.", "public")
        ui.stat_tiles([
            ("luggage", "Trips", f"{life['trips']}"),
            ("receipt_long", "Bookings", f"{life['bookings']}"),
            ("flight", "Flights", f"{life['flights']}"),
            ("location_city", "Places", f"{life['places']}"),
            ("public", "Distance", f"{life['km']:,.0f} km"),
        ])
        laps = life["km"] / extras.EARTH_KM
        st.caption(f"🌍 That's {laps:.0%} of the way around the Earth." if laps < 1
                   else f"🌍 That's {laps:.1f} times around the Earth!")


# ============================================================
#  PAGE: ⚙️ SETTINGS
# ============================================================
def page_settings():
    trip_strip()
    ui.section("Trip settings", f"Everything for {trip['name']} in one place.", "settings")

    with st.container(border=True):
        ui.section("Trip name", "The email forwarding address stays the same.", "edit")
        with st.form(f"rename_{trip_id}"):
            new_name = st.text_input("Trip name", value=trip["name"], label_visibility="collapsed")
            renamed = st.form_submit_button("💾 Rename", type="primary")
        if renamed and new_name.strip() and new_name.strip() != trip["name"]:
            core.db().table("trips").update({"name": new_name.strip()}).eq("id", trip_id).execute()
            done("✏️ Trip renamed")

    with st.container(border=True):
        ui.section("Cover photo", "", "image")
        cover_photo_controls(trip, trip_place_list)

    with st.container(border=True):
        ui.section("Morning digest", "", "mark_email_read")
        digest_panel(trip, rows, len(pending))

    with st.container(border=True):
        ui.section("Email inbox", "", "mail")
        address = core.trip_address(trip["email_code"])
        if address:
            st.markdown("Forward confirmations for this trip to:")
            st.code(address, language=None)
            st.caption("Emails sent to the plain inbox address (without +code) go to "
                       "'📥 Unsorted emails'.")
        else:
            st.warning("Email forwarding isn't set up yet. Add EMAIL_ADDRESS and "
                       "EMAIL_APP_PASSWORD to the app's Secrets.")
        log = cached_emails()
        if log:
            st.markdown("**Recently processed emails**")
            st.dataframe(pd.DataFrame([{
                "When (UTC)": (e.get("processed_at") or "")[:16].replace("T", " "),
                "Subject": e.get("subject") or "",
                "Trip": trip_names.get(e.get("trip_id"), "—"),
                "Result": e.get("status") or "",
            } for e in log]), hide_index=True)

    with st.container(border=True):
        ui.section("Backup", "", "backup")
        backup_panel()

    with st.container(border=True):
        ui.section("Delete this trip", "Permanently deletes the trip and ALL its bookings.",
                   "delete")
        sure = st.checkbox(f"Yes, delete '{trip['name']}'")
        if st.button("Delete trip", disabled=not sure):
            core.delete_trip(trip_id)
            st.session_state["_next_trip"] = "reset"
            st.query_params.clear()
            done("🗑️ Trip deleted")


# ============================================================
#  TOP MENU (only the page you're looking at is built)
# ============================================================
PAGE_TODAY = st.Page(page_today, title="Today", icon=":material/home:", default=True)
PAGE_ITIN = st.Page(page_itinerary, title="Itinerary" + (f" ({len(pending)})" if pending else ""),
                    icon=":material/event_note:", url_path="itinerary")
PAGE_ADD = st.Page(page_add, title="Add", icon=":material/add_circle:", url_path="add")
PAGE_MAP = st.Page(page_map, title="Map", icon=":material/map:", url_path="map")
PAGE_ASSIST = st.Page(page_assistant, title="Assistant", icon=":material/auto_awesome:",
                      url_path="assistant")
PAGE_STATS = st.Page(page_stats, title="Stats", icon=":material/insights:", url_path="stats")
PAGE_SETTINGS = st.Page(page_settings, title="Settings", icon=":material/settings:",
                        url_path="settings")
ALL_PAGES = [PAGE_TODAY, PAGE_ITIN, PAGE_ADD, PAGE_MAP, PAGE_ASSIST, PAGE_STATS, PAGE_SETTINGS]
try:
    nav = st.navigation(ALL_PAGES, position="top")
except TypeError:                       # older Streamlit: menu in the sidebar instead
    nav = st.navigation(ALL_PAGES)
nav.run()


# ============================================================
#  AUTOMATIC INBOX CHECK - runs last, after the page is visible
# ============================================================
with st.spinner("📧 Checking the trip inbox for new emails…"):
    inbox_result = auto_check_inbox()
st.session_state["_inbox_error"] = inbox_result.get("error")
if (inbox_result.get("processed")
        and st.session_state.get("_inbox_seen") != inbox_result.get("checked_at")):
    st.session_state["_inbox_seen"] = inbox_result.get("checked_at")
    new_saved = [p for p in inbox_result["processed"] if p["status"].startswith("saved")]
    cached_emails.clear()
    if new_saved:
        done(f"📥 {len(new_saved)} new emailed booking(s). Open the Itinerary to review them.")
