# ============================================================
#  ui.py - the look and feel of the Travel Organizer.
#  Colour themes, fonts and the HTML for banners, tiles and cards.
#  Choose a theme with the APP_THEME secret:
#  "reef" (default), "reef_peach", "reef_deep",
#  "lagoon", "sunset", "jungle" or "ocean".
# ============================================================
import html

import streamlit as st

# ---------- Colour themes ----------
# c1 / c2 / c3 = main gradient colours, light = pale background, soft = borders,
# deep = dark text, glow1 / glow2 = page background glow, rgb = main shadow colour,
# a1 / a2 = accent colours (main buttons, highlights), argb = accent shadow colour,
# atext = accent colour used for small text (a little darker, so it is easy to read)
_TEAL = {"c1": "#0F766E", "c2": "#0D9488", "c3": "#2DD4BF", "light": "#F0FDFA",
         "soft": "#99F6E4", "deep": "#115E59", "glow1": "#CCFBF1", "rgb": "13,148,136"}

PALETTES = {
    "reef":       {**_TEAL, "glow2": "#FFE4DC",
                   "a1": "#F25F4C", "a2": "#FF8A65", "argb": "242,95,76", "atext": "#D9452F"},
    "reef_peach": {**_TEAL, "glow2": "#FFEDE5",
                   "a1": "#FB8B74", "a2": "#FFB199", "argb": "251,139,116", "atext": "#D9573F"},
    "reef_deep":  {**_TEAL, "glow2": "#FFDCD3",
                   "a1": "#E8503A", "a2": "#F2765E", "argb": "232,80,58", "atext": "#C93C27"},
    "lagoon": {"c1": "#0F766E", "c2": "#0D9488", "c3": "#0EA5E9", "light": "#F0FDFA",
               "soft": "#99F6E4", "deep": "#115E59", "glow1": "#CCFBF1",
               "glow2": "#E0F2FE", "rgb": "13,148,136",
               "a1": "#0F766E", "a2": "#0D9488", "argb": "13,148,136", "atext": "#0F766E"},
    "sunset": {"c1": "#E11D48", "c2": "#F97316", "c3": "#FBBF24", "light": "#FFF1F2",
               "soft": "#FECDD3", "deep": "#9F1239", "glow1": "#FFE4E6",
               "glow2": "#FEF3C7", "rgb": "225,29,72",
               "a1": "#E11D48", "a2": "#F97316", "argb": "225,29,72", "atext": "#BE123C"},
    "jungle": {"c1": "#166534", "c2": "#16A34A", "c3": "#84CC16", "light": "#F0FDF4",
               "soft": "#BBF7D0", "deep": "#14532D", "glow1": "#DCFCE7",
               "glow2": "#ECFCCB", "rgb": "22,163,74",
               "a1": "#166534", "a2": "#16A34A", "argb": "22,163,74", "atext": "#166534"},
    "ocean":  {"c1": "#1E3A8A", "c2": "#2563EB", "c3": "#0EA5E9", "light": "#EFF6FF",
               "soft": "#BFDBFE", "deep": "#1E3A8A", "glow1": "#DBEAFE",
               "glow2": "#E0F2FE", "rgb": "37,99,235",
               "a1": "#1E3A8A", "a2": "#2563EB", "argb": "37,99,235", "atext": "#1E3A8A"},
}


def _palette():
    try:
        name = str(st.secrets.get("APP_THEME", "reef") or "reef")
    except Exception:
        name = "reef"
    return PALETTES.get(name.strip().lower(), PALETTES["reef"])


PALETTE = _palette()
# Map colours (used by app.py): route line = main colour, dots = accent colour
MAP_LINE = [int(x) for x in PALETTE["rgb"].split(",")] + [170]
MAP_DOT = [int(x) for x in PALETTE["argb"].split(",")] + [230]

# Colour of each booking type (stripe on the card + label colour)
TYPE_COLORS = {"flight": "#3B82F6", "hotel": "#8B5CF6", "car": "#F59E0B",
               "train": "#10B981", "bus": "#14B8A6", "activity": "#EC4899",
               "restaurant": "#F97316", "cruise": "#0EA5E9", "other": "#64748B"}

BASE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Poppins:wght@600;700&display=swap');

.stApp {
  background:
    radial-gradient(1100px 420px at 5% -10%, __GLOW1__ 0%, transparent 60%),
    radial-gradient(900px 420px at 100% 0%, __GLOW2__ 0%, transparent 55%),
    #F7F8FC;
}
.stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea {
  font-family: 'Inter', sans-serif;
}
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {
  font-family: 'Poppins', 'Inter', sans-serif; color: #1E293B; letter-spacing: -0.01em;
}
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stDecoration"] { display: none; }
footer { visibility: hidden; }
.block-container { padding-top: 2.2rem; padding-bottom: 4rem; max-width: 1180px; }

/* ---------- Banner ---------- */
.hero {
  position: relative; overflow: hidden; border-radius: 24px;
  padding: 1.6rem 1.8rem; margin-bottom: 1.1rem; color: #fff;
  background:
    radial-gradient(circle at 92% 0%, rgba(__ARGB__, .55) 0%, transparent 45%),
    linear-gradient(120deg, __C1__ 0%, __C2__ 55%, __C3__ 100%);
  box-shadow: 0 18px 40px rgba(__RGB__, .25);
}
.hero::after {
  content: "✈"; position: absolute; right: 1.5rem; top: -0.8rem;
  font-size: 7.5rem; opacity: .14; transform: rotate(-12deg);
}
.hero-title { font-family: 'Poppins', sans-serif; font-size: 2rem; font-weight: 700; line-height: 1.2; }
.hero-sub { opacity: .92; margin-top: .3rem; font-size: 1rem; }
.hero-chips { margin-top: .85rem; display: flex; flex-wrap: wrap; gap: .45rem; }
.hero-chip {
  background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.3);
  padding: .25rem .75rem; border-radius: 999px; font-size: .85rem;
}

/* ---------- Summary tiles ---------- */
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
         gap: .8rem; margin: .2rem 0 .6rem; }
.tile { display: flex; gap: .75rem; align-items: center; background: #fff;
        border: 1px solid #E6E9F2; border-radius: 18px; padding: .85rem 1rem;
        box-shadow: 0 6px 18px rgba(30,41,59,.05); }
.tile-icon { font-size: 1.45rem; width: 2.6rem; height: 2.6rem; flex-shrink: 0;
             display: flex; align-items: center; justify-content: center;
             border-radius: 14px; background: __LIGHT__; }
.tile-label { font-size: .74rem; color: #64748B; text-transform: uppercase;
              letter-spacing: .05em; font-weight: 600; }
.tile-value { font-size: 1.05rem; font-weight: 700; color: #1E293B; line-height: 1.3; }

/* ---------- Day headers ---------- */
.day { display: flex; align-items: center; gap: .9rem; margin: 1.7rem 0 .7rem; }
.day-badge {
  width: 3.4rem; height: 3.6rem; flex-shrink: 0; border-radius: 16px; color: #fff;
  background: linear-gradient(135deg, __C1__, __C2__);
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  font-family: 'Poppins', sans-serif; font-weight: 700; font-size: 1.35rem; line-height: 1;
  box-shadow: 0 8px 18px rgba(__RGB__,.25);
}
.day-badge span { font-size: .68rem; font-weight: 600; letter-spacing: .08em;
                  margin-top: .25rem; opacity: .9; }
.day-title { font-family: 'Poppins', sans-serif; font-weight: 600; font-size: 1.15rem; color: #1E293B; }
.day-today { background: rgba(__ARGB__, .16); color: __ATEXT__; font-size: .7rem; font-weight: 700;
             padding: .12rem .5rem; border-radius: 999px; margin-left: .45rem;
             vertical-align: middle; font-family: 'Inter', sans-serif; }
.day-sub { color: #475569; font-size: .88rem; margin-top: .15rem; }

/* ---------- Cards ---------- */
[class*="st-key-res_"], [class*="st-key-pend_"], [class*="st-key-act_"] {
  background: #FFFFFF; border: 1px solid #E6E9F2; border-radius: 18px;
  padding: 1rem 1.1rem .7rem 1.1rem; margin-bottom: .25rem;
  box-shadow: 0 6px 18px rgba(30,41,59,.06); transition: box-shadow .15s ease;
}
[class*="st-key-res_"]:hover, [class*="st-key-act_"]:hover {
  box-shadow: 0 12px 28px rgba(__ARGB__,.15);
}
[class*="st-key-pend_"] { border-left: 6px solid #F59E0B !important; background: #FFFBEB; }
[class*="st-key-act_"] { border-top: 4px solid __A1__; }
.rc-top { display: flex; align-items: center; gap: .45rem; flex-wrap: wrap; margin-bottom: .4rem; }
.rc-type { font-size: .7rem; font-weight: 700; letter-spacing: .06em;
           padding: .22rem .62rem; border-radius: 999px; }
.rc-time { font-size: .84rem; font-weight: 600; color: #334155; background: #F1F5F9;
           padding: .18rem .55rem; border-radius: 8px; }
.rc-title { font-family: 'Poppins', sans-serif; font-weight: 600; font-size: 1.12rem;
            color: #0F172A; margin-bottom: .45rem; line-height: 1.35; }
.rc-meta { display: flex; flex-wrap: wrap; gap: .4rem; margin-bottom: .2rem; }
.rc-text { color: #475569; font-size: .92rem; margin: .3rem 0 .45rem; line-height: 1.5; }
.chip { font-size: .82rem; background: #F8FAFC; border: 1px solid #E2E8F0; color: #334155;
        padding: .2rem .62rem; border-radius: 999px; }
.chip-conf { font-family: ui-monospace, Menlo, monospace; background: __LIGHT__;
             border-color: __SOFT__; color: __DEEP__; }
.badge-review { background: #FEF3C7; color: #92400E; font-size: .72rem; font-weight: 700;
                padding: .2rem .6rem; border-radius: 999px; }

/* ---------- Section titles and empty states ---------- */
.section { margin: .4rem 0 .9rem; }
.section-title { font-family: 'Poppins', sans-serif; font-weight: 700; font-size: 1.3rem; color: #1E293B; }
.section-sub { color: #64748B; font-size: .92rem; margin-top: .1rem; }
.empty { text-align: center; padding: 2.4rem 1rem; background: #fff; margin: .8rem 0;
         border: 2px dashed __SOFT__; border-radius: 22px; }
.empty-icon { font-size: 3rem; }
.empty-title { font-family: 'Poppins', sans-serif; font-weight: 600; font-size: 1.2rem;
               margin-top: .4rem; color: #1E293B; }
.empty-text { color: #64748B; margin-top: .25rem; }
.brand { font-family: 'Poppins', sans-serif; font-weight: 700; font-size: 1.35rem; color: #1E293B; }
.brand-sub { color: #64748B; font-size: .85rem; margin-bottom: .6rem; }

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab-list"] {
  gap: .35rem; background: #fff; padding: .35rem; border-radius: 16px;
  border: 1px solid #E6E9F2; box-shadow: 0 4px 14px rgba(30,41,59,.05); overflow-x: auto;
}
.stTabs [data-baseweb="tab"] {
  height: auto; padding: .5rem .95rem; border-radius: 12px; font-weight: 600;
  color: #475569; background: transparent;
}
.stTabs [aria-selected="true"] { background: linear-gradient(120deg, __C1__, __C2__); }
.stTabs [aria-selected="true"] p { color: #fff !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

/* ---------- Buttons and inputs ---------- */
[data-testid="stButton"] button, [data-testid="stDownloadButton"] button,
[data-testid="stFormSubmitButton"] button, [data-testid="stLinkButton"] a {
  border-radius: 12px; font-weight: 600; transition: all .15s ease;
}
[data-testid="stButton"] button:hover, [data-testid="stDownloadButton"] button:hover,
[data-testid="stLinkButton"] a:hover { border-color: __A1__; color: __ATEXT__; }
button[kind="primary"], button[kind="primaryFormSubmit"],
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {
  background: linear-gradient(120deg, __A1__, __A2__) !important; border: none !important;
  color: #fff !important; box-shadow: 0 8px 18px rgba(__ARGB__,.28);
}
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {
  border-radius: 12px !important;
}
[data-testid="stExpander"] details {
  border-radius: 14px; border: 1px solid #E6E9F2; background: #FAFBFF;
}
[data-testid="stAlert"] { border-radius: 14px; }
[data-testid="stForm"] { border-radius: 18px; background: #fff; border: 1px solid #E6E9F2; }

/* ---------- Tool picker (radio as pills) ---------- */
[data-testid="stRadio"] [role="radiogroup"] { gap: .4rem; flex-wrap: wrap; }
[data-testid="stRadio"] [role="radiogroup"] > label {
  background: #fff; border: 1px solid #E2E8F0; padding: .4rem .85rem;
  border-radius: 999px; margin: 0 !important;
}
[data-testid="stRadio"] [role="radiogroup"] > label:has(input:checked) {
  border-color: __A1__; background: rgba(__ARGB__, .08);
}

/* ---------- Sidebar and chat ---------- */
[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #E6E9F2; }
[data-testid="stChatMessage"] {
  background: #fff; border: 1px solid #E6E9F2; border-radius: 18px;
  padding: .8rem 1rem; box-shadow: 0 4px 14px rgba(30,41,59,.05);
}

/* ---------- Phones ---------- */
@media (max-width: 640px) {
  .block-container { padding-top: 1rem; }
  .hero { padding: 1.2rem 1.2rem; border-radius: 20px; }
  .hero-title { font-size: 1.5rem; }
  .hero::after { font-size: 5rem; }
}
"""


def _themed_css():
    css = BASE_CSS
    for key, value in PALETTE.items():
        css = css.replace(f"__{key.upper()}__", value)
    return css


def _type_rules():
    return "".join(f'[class*="st-key-res_{t}_"]{{border-left:6px solid {c} !important;}}'
                   for t, c in TYPE_COLORS.items())


def apply_theme():
    """Load fonts and styles. Call once, right after st.set_page_config."""
    st.markdown("<style>" + _themed_css() + _type_rules() + "</style>", unsafe_allow_html=True)


def esc(s):
    """Make text safe to put inside HTML (also removes line breaks and $ signs)."""
    text = html.escape(str(s if s is not None else ""))
    return text.replace("\n", " ").replace("\r", " ").replace("$", "&#36;")


def type_of(r):
    t = str(r.get("type") or "other").lower()
    return t if t in TYPE_COLORS else "other"


def _show(markup):
    st.markdown(markup, unsafe_allow_html=True)


def hero(title, subtitle="", chips=()):
    chip_html = "".join(f'<span class="hero-chip">{esc(c)}</span>' for c in chips if c)
    _show(f'<div class="hero"><div class="hero-title">{esc(title)}</div>'
          f'<div class="hero-sub">{esc(subtitle)}</div>'
          f'<div class="hero-chips">{chip_html}</div></div>')


def stat_tiles(tiles):
    """tiles: list of (icon, label, value)"""
    inner = "".join(
        f'<div class="tile"><div class="tile-icon">{esc(i)}</div><div>'
        f'<div class="tile-label">{esc(l)}</div><div class="tile-value">{esc(v)}</div>'
        f'</div></div>' for i, l, v in tiles)
    _show(f'<div class="tiles">{inner}</div>')


def day_header(d, sub="", is_today=False):
    if d:
        badge = f'<div class="day-badge">{d.day}<span>{d.strftime("%b").upper()}</span></div>'
        title = f'{d.strftime("%A")}, {d.day} {d.strftime("%B %Y")}'
    else:
        badge = '<div class="day-badge">?<span>DATE</span></div>'
        title = "No date"
    today = '<span class="day-today">TODAY</span>' if is_today else ""
    _show(f'<div class="day">{badge}<div><div class="day-title">{esc(title)}{today}</div>'
          f'<div class="day-sub">{esc(sub)}</div></div></div>')


def res_card_html(r, icon, review=False):
    t = type_of(r)
    color = TYPE_COLORS[t]
    top = (f'<span class="rc-type" style="background:{color}1F;color:{color}">'
           f'{esc(icon)} {t.upper()}</span>')
    if review:
        top += f'<span class="rc-time">📅 {esc(r.get("start_date") or "no date")}</span>'
    if r.get("start_time"):
        top += f'<span class="rc-time">🕒 {esc(r["start_time"])}</span>'
    if review:
        top += '<span class="badge-review">NEEDS REVIEW</span>'
    chips = []
    if r.get("end_date") or r.get("end_time"):
        chips.append(f"⏳ Until {r.get('end_date') or ''} {r.get('end_time') or ''}".strip())
    if r.get("location"):
        chips.append("📍 " + str(r["location"]))
    if r.get("provider"):
        chips.append("🏢 " + str(r["provider"]))
    chip_html = "".join(f'<span class="chip">{esc(c)}</span>' for c in chips)
    if r.get("confirmation_number"):
        chip_html += f'<span class="chip chip-conf">🔖 {esc(r["confirmation_number"])}</span>'
    return (f'<div class="rc-top">{top}</div>'
            f'<div class="rc-title">{esc(r.get("title") or "Reservation")}</div>'
            f'<div class="rc-meta">{chip_html}</div>')


def activity_html(a, icon, cat, sdate):
    top = (f'<span class="rc-type" style="background:{PALETTE["a1"]}26;'
           f'color:{PALETTE["atext"]}">{esc(icon)} {esc(cat.upper())}</span>')
    if a.get("book_ahead") is True:
        top += '<span class="badge-review">BOOK AHEAD</span>'
    chips = [f"📍 {a['place']}" if a.get("place") else None,
             f"📅 {sdate:%a %d %b}" if sdate else None,
             f"🌤️ {a['best_time']}" if a.get("best_time") else None,
             f"⏱️ about {a['duration_hours']} h" if a.get("duration_hours") else None,
             f"💰 {a['approx_cost']}" if a.get("approx_cost") else None]
    chip_html = "".join(f'<span class="chip">{esc(c)}</span>' for c in chips if c)
    body = ""
    if a.get("description"):
        body += f'<div class="rc-text">{esc(a["description"])}</div>'
    if a.get("why"):
        body += f'<div class="rc-text"><i>✨ {esc(a["why"])}</i></div>'
    if a.get("tip"):
        body += f'<div class="rc-text">💡 <b>Tip:</b> {esc(a["tip"])}</div>'
    return (f'<div class="rc-top">{top}</div>'
            f'<div class="rc-title">{esc(a.get("name") or "Activity")}</div>'
            f'{body}<div class="rc-meta">{chip_html}</div>')


def section(title, sub=""):
    sub_html = f'<div class="section-sub">{esc(sub)}</div>' if sub else ""
    _show(f'<div class="section"><div class="section-title">{esc(title)}</div>{sub_html}</div>')


def empty(icon, title, text=""):
    _show(f'<div class="empty"><div class="empty-icon">{esc(icon)}</div>'
          f'<div class="empty-title">{esc(title)}</div>'
          f'<div class="empty-text">{esc(text)}</div></div>')


def sidebar_brand():
    st.markdown('<div class="brand">✈️ Travel Organizer</div>'
                '<div class="brand-sub">All your bookings, day by day</div>',
        unsafe_allow_html=True)
