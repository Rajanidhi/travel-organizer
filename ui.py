# ============================================================
#  ui.py - the look and feel of the Travel Organizer.
#  Colour themes, dark mode, icons, 3D effects, animations and
#  the HTML for banners, tiles, cards and badges.
#  Secrets you can use:
#    APP_THEME      = "reef" (default), "reef_peach", "reef_deep",
#                     "lagoon", "sunset", "jungle" or "ocean"
#    APP_ANIMATIONS = "on" (default) or "off"
# ============================================================
import html
import re

import streamlit as st

# ---------- Colour themes ----------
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


def _secret(name, default):
    try:
        return str(st.secrets.get(name, default) or default).strip().lower()
    except Exception:
        return default


PALETTE = PALETTES.get(_secret("APP_THEME", "reef"), PALETTES["reef"])
ANIMATIONS = _secret("APP_ANIMATIONS", "on") != "off"

# Map colours (used by app.py): route = main colour, stops = accent colour
MAP_LINE = [int(x) for x in PALETTE["rgb"].split(",")] + [200]
MAP_DOT = [int(x) for x in PALETTE["argb"].split(",")] + [235]

TYPE_COLORS = {"flight": "#3B82F6", "hotel": "#8B5CF6", "car": "#F59E0B",
               "train": "#10B981", "bus": "#14B8A6", "activity": "#EC4899",
               "restaurant": "#F97316", "cruise": "#0EA5E9", "other": "#64748B"}
TYPE_SYMBOLS = {"flight": "flight", "hotel": "hotel", "car": "directions_car",
                "train": "train", "bus": "directions_bus", "activity": "local_activity",
                "restaurant": "restaurant", "cruise": "directions_boat", "other": "push_pin"}
ACTIVITY_SYMBOLS = {"sightseeing": "photo_camera", "food": "restaurant", "nature": "park",
                    "culture": "theater_comedy", "shopping": "shopping_bag",
                    "nightlife": "nightlife", "family": "family_restroom",
                    "adventure": "hiking", "relaxation": "spa"}
TRANSPORT = ("flight", "train", "bus", "cruise")
_MATERIAL = re.compile(r"^[a-z0-9_]+$")

BASE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Poppins:wght@600;700;800&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200&display=block');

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

/* ---------- Icons ---------- */
.mi {
  font-family: 'Material Symbols Rounded'; font-weight: normal; font-style: normal;
  font-size: 1.15em; line-height: 1; letter-spacing: normal; text-transform: none;
  display: inline-block; white-space: nowrap; vertical-align: -0.2em;
  font-feature-settings: 'liga'; -webkit-font-smoothing: antialiased;
  font-variation-settings: 'FILL' 1, 'wght' 500, 'GRAD' 0, 'opsz' 24;
}
.bubble {
  width: 2.7rem; height: 2.7rem; flex-shrink: 0; border-radius: 15px; color: #fff;
  display: flex; align-items: center; justify-content: center; font-size: 1.3rem;
  background: linear-gradient(145deg, __C3__, __C1__);
  box-shadow: 0 8px 16px rgba(__RGB__,.35), inset 0 2px 0 rgba(255,255,255,.35),
              inset 0 -3px 0 rgba(0,0,0,.15);
  transform: perspective(240px) rotateX(10deg); transition: transform .25s ease;
}
.bubble .mi { font-size: 1.45rem; vertical-align: 0; }
.bubble.accent {
  background: linear-gradient(145deg, __A2__, __A1__);
  box-shadow: 0 8px 16px rgba(__ARGB__,.35), inset 0 2px 0 rgba(255,255,255,.35),
              inset 0 -3px 0 rgba(0,0,0,.12);
}
.bubble.sm { width: 2.2rem; height: 2.2rem; border-radius: 12px; }
.bubble.sm .mi { font-size: 1.2rem; }
.bubble.lg { width: 4.4rem; height: 4.4rem; border-radius: 22px; margin: 0 auto; }
.bubble.lg .mi { font-size: 2.4rem; }

/* ---------- Banner ---------- */
.hero {
  position: relative; overflow: hidden; border-radius: 26px;
  padding: 1.7rem 1.9rem 1.5rem; margin-bottom: 1.1rem; color: #fff;
  background:
    radial-gradient(circle at 92% 0%, rgba(__ARGB__, .55) 0%, transparent 45%),
    linear-gradient(120deg, __C1__ 0%, __C2__ 45%, __C3__ 100%);
  background-size: 100% 100%, 220% 220%;
  box-shadow: 0 22px 45px rgba(__RGB__, .28), inset 0 1px 0 rgba(255,255,255,.25);
}
.hero::before {
  content: ""; position: absolute; width: 280px; height: 280px; right: -70px; bottom: -150px;
  border-radius: 50%; background: rgba(255,255,255,.10);
}
.hero::after {
  content: ""; position: absolute; width: 180px; height: 180px; left: -60px; top: -90px;
  border-radius: 50%; background: rgba(255,255,255,.08);
}
.hero.photo {
  background-size: cover !important; background-position: center !important;
  animation: none !important; min-height: 14rem;
  display: flex; flex-direction: column; justify-content: flex-end;
}
.hero.photo::before, .hero.photo::after { display: none; }
.hero-credit { position: absolute; right: .9rem; bottom: .45rem; font-size: .65rem;
               opacity: .75; z-index: 1; }
.hero-plane {
  position: absolute; right: 1.6rem; top: 1.1rem; font-size: 3rem; opacity: .9;
  transform: rotate(45deg); filter: drop-shadow(0 8px 10px rgba(0,0,0,.18));
}
.hero-plane .mi { font-size: 3.2rem; }
.hero-inner { position: relative; z-index: 1; padding-right: 3.5rem; }
.hero-title { font-family: 'Poppins', sans-serif; font-size: 2.05rem; font-weight: 800;
              line-height: 1.2; text-shadow: 0 2px 10px rgba(0,0,0,.18); }
.hero-sub { opacity: .95; margin-top: .3rem; font-size: 1rem; }
.hero-chips { margin-top: .85rem; display: flex; flex-wrap: wrap; gap: .45rem; }
.hero-chip {
  background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.32);
  padding: .25rem .75rem; border-radius: 999px; font-size: .85rem;
  backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px);
}
.hero-progress-label { margin-top: 1rem; font-size: .8rem; font-weight: 600;
                       letter-spacing: .04em; opacity: .95; }
.hero-progress { margin-top: .35rem; height: 9px; background: rgba(255,255,255,.22);
                 border-radius: 999px; overflow: hidden; }
.hero-progress > div { position: relative; overflow: hidden; height: 100%; min-width: 9px;
                       border-radius: 999px;
                       background: linear-gradient(90deg, #FFFFFF, rgba(255,255,255,.75)); }

/* ---------- Summary tiles (frosted glass) ---------- */
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
         gap: .8rem; margin: .2rem 0 .6rem; }
.tile {
  display: flex; gap: .8rem; align-items: center; padding: .85rem 1rem; border-radius: 18px;
  background: rgba(255,255,255,.78); border: 1px solid rgba(255,255,255,.95);
  backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
  box-shadow: 0 8px 22px rgba(30,41,59,.07);
  transition: transform .2s ease, box-shadow .2s ease;
}
.tile:hover { transform: translateY(-3px); box-shadow: 0 14px 28px rgba(__RGB__,.16); }
.tile-label { font-size: .72rem; color: #64748B; text-transform: uppercase;
              letter-spacing: .05em; font-weight: 600; }
.tile-value { font-size: 1.05rem; font-weight: 700; color: #1E293B; line-height: 1.3; }

/* ---------- Day headers (tear-off calendar page) ---------- */
.day { display: flex; align-items: center; gap: .95rem; margin: 1.8rem 0 .75rem; }
.day-badge {
  width: 3.5rem; flex-shrink: 0; border-radius: 14px; overflow: hidden; background: #fff;
  text-align: center; display: flex; flex-direction: column;
  box-shadow: 0 10px 22px rgba(__RGB__,.22), 0 3px 0 #E2E8F0;
  transform: perspective(300px) rotateX(8deg);
}
.db-top { background: linear-gradient(120deg, __C1__, __C2__); color: #fff; font-size: .66rem;
          font-weight: 700; letter-spacing: .1em; padding: .22rem 0; }
.day-badge.today .db-top { background: linear-gradient(120deg, __A1__, __A2__); }
.db-num { font-family: 'Poppins', sans-serif; font-weight: 800; font-size: 1.45rem;
          color: #0F172A; line-height: 1; padding: .3rem 0 .15rem; }
.db-dow { font-size: .62rem; color: #64748B; font-weight: 700; letter-spacing: .06em;
          padding-bottom: .32rem; }
.day-title { font-family: 'Poppins', sans-serif; font-weight: 600; font-size: 1.15rem; color: #1E293B; }
.day-today { background: rgba(__ARGB__, .16); color: __ATEXT__; font-size: .7rem; font-weight: 700;
             padding: .14rem .55rem; border-radius: 999px; margin-left: .45rem;
             vertical-align: middle; font-family: 'Inter', sans-serif; }
.pulse { width: .5rem; height: .5rem; border-radius: 50%; background: __A1__;
         display: inline-block; margin-right: .32rem; vertical-align: .05em; }
.day-sub { color: #475569; font-size: .88rem; margin-top: .15rem; }

/* ---------- Cards (3D lift on hover) ---------- */
[class*="st-key-res_"], [class*="st-key-pend_"], [class*="st-key-act_"] {
  background: #FFFFFF; border: 1px solid #E6E9F2; border-radius: 18px;
  padding: 1rem 1.1rem .7rem 1.1rem; margin-bottom: .3rem;
  box-shadow: 0 6px 18px rgba(30,41,59,.06);
  transition: transform .25s ease, box-shadow .25s ease;
}
[class*="st-key-res_"]:hover:not(:has(details[open])),
[class*="st-key-act_"]:hover:not(:has(details[open])),
[class*="st-key-pend_"]:hover:not(:has(details[open])) {
  transform: perspective(1000px) rotateX(2deg) translateY(-4px);
  box-shadow: 0 18px 36px rgba(__ARGB__,.18);
}
[class*="st-key-res_"]:hover .bubble, [class*="st-key-act_"]:hover .bubble,
[class*="st-key-pend_"]:hover .bubble, .tile:hover .bubble {
  transform: perspective(240px) rotateX(0deg) rotateY(-14deg) scale(1.08);
}
[class*="st-key-pend_"] { border-left: 6px solid #F59E0B !important; background: #FFFBEB; }
[class*="st-key-act_"] { border-top: 4px solid __A1__; }
.rc { display: flex; gap: .9rem; align-items: flex-start; }
.rc-body { flex: 1; min-width: 0; }
.rc-top { display: flex; align-items: center; gap: .45rem; flex-wrap: wrap; margin-bottom: .35rem; }
.rc-type { font-size: .68rem; font-weight: 700; letter-spacing: .07em;
           padding: .2rem .6rem; border-radius: 999px; }
.rc-time { font-size: .84rem; font-weight: 600; color: #334155; background: #F1F5F9;
           padding: .16rem .55rem; border-radius: 8px; }
.rc-title { font-family: 'Poppins', sans-serif; font-weight: 600; font-size: 1.12rem;
            color: #0F172A; margin-bottom: .45rem; line-height: 1.35; }
.rc-meta { display: flex; flex-wrap: wrap; gap: .4rem; margin-bottom: .2rem; }
.rc-text { color: #475569; font-size: .92rem; margin: .3rem 0 .45rem; line-height: 1.5; }
.chip { font-size: .82rem; background: #F8FAFC; border: 1px solid #E2E8F0; color: #334155;
        padding: .2rem .62rem; border-radius: 999px; }
.chip .mi { color: #64748B; font-size: 1.05em; margin-right: .1rem; }
.chip-conf { font-family: ui-monospace, Menlo, monospace; background: __LIGHT__;
             border-color: __SOFT__; color: __DEEP__; }
.chip-conf .mi { color: __DEEP__; }
.badge-review { background: #FEF3C7; color: #92400E; font-size: .7rem; font-weight: 700;
                padding: .2rem .6rem; border-radius: 999px; }

/* ---------- Boarding-pass route ---------- */
.route { display: flex; align-items: center; gap: .8rem; margin: .15rem 0 .6rem;
         background: linear-gradient(90deg, #F8FAFC, #FFFFFF); border: 1px dashed #CBD5E1;
         border-radius: 14px; padding: .55rem .9rem; }
.route-end { min-width: 0; }
.route-end.right { text-align: right; }
.route-code { font-family: 'Poppins', sans-serif; font-weight: 800; font-size: 1.4rem;
              color: #0F172A; line-height: 1.1; letter-spacing: .02em; }
.route-city { font-size: .75rem; color: #64748B; white-space: nowrap; overflow: hidden;
              text-overflow: ellipsis; max-width: 11rem; }
.route-line { flex: 1; position: relative; border-top: 2px dashed #94A3B8; min-width: 2.5rem; }
.route-line .mi { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -55%);
                  background: #fff; padding: 0 .25rem; font-size: 1.5rem; }
.route-line .mi.rot { transform: translate(-50%, -55%) rotate(90deg); }

/* ---------- Badges ---------- */
.bdgs { display: grid; grid-template-columns: repeat(auto-fill, minmax(165px, 1fr));
        gap: .8rem; margin: .3rem 0 1.1rem; }
.bdg { background: #fff; border: 1px solid #E6E9F2; border-radius: 18px; padding: 1rem .8rem;
       text-align: center; box-shadow: 0 6px 18px rgba(30,41,59,.06);
       transition: transform .2s ease, box-shadow .2s ease; }
.bdg:hover { transform: translateY(-4px) rotate(-1deg); box-shadow: 0 14px 28px rgba(__ARGB__,.18); }
.bdg .bubble { margin: 0 auto .6rem; width: 3.4rem; height: 3.4rem; border-radius: 50%; }
.bdg .bubble .mi { font-size: 1.8rem; }
.bdg-name { font-family: 'Poppins', sans-serif; font-weight: 700; color: #1E293B; font-size: .98rem; }
.bdg-how { color: #64748B; font-size: .78rem; margin-top: .2rem; line-height: 1.35; }
.bdg-tag { display: inline-block; margin-top: .5rem; font-size: .66rem; font-weight: 700;
           letter-spacing: .06em; padding: .15rem .55rem; border-radius: 999px;
           background: rgba(__ARGB__,.14); color: __ATEXT__; }
.bdg.locked { opacity: .55; filter: grayscale(.9); }
.bdg.locked .bdg-tag { background: #F1F5F9; color: #64748B; }

/* ---------- Section titles and empty states ---------- */
.section { display: flex; align-items: center; gap: .75rem; margin: .5rem 0 .9rem; }
.section-title { font-family: 'Poppins', sans-serif; font-weight: 700; font-size: 1.28rem; color: #1E293B; }
.section-sub { color: #64748B; font-size: .9rem; margin-top: .05rem; }
.empty { text-align: center; padding: 2.4rem 1rem; background: rgba(255,255,255,.85); margin: .8rem 0;
         border: 2px dashed __SOFT__; border-radius: 22px; }
.empty-title { font-family: 'Poppins', sans-serif; font-weight: 600; font-size: 1.2rem;
               margin-top: .9rem; color: #1E293B; }
.empty-text { color: #64748B; margin-top: .25rem; }
.brand-row { display: flex; align-items: center; gap: .7rem; margin-bottom: .7rem; }
.brand { font-family: 'Poppins', sans-serif; font-weight: 700; font-size: 1.25rem; color: #1E293B; }
.brand-sub { color: #64748B; font-size: .8rem; }

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab-list"] {
  gap: .35rem; background: #fff; padding: .35rem; border-radius: 16px;
  border: 1px solid #E6E9F2; box-shadow: 0 4px 14px rgba(30,41,59,.05); overflow-x: auto;
}
.stTabs [data-baseweb="tab"] {
  height: auto; padding: .5rem .95rem; border-radius: 12px; font-weight: 600;
  color: #475569; background: transparent; transition: background .2s ease;
}
.stTabs [data-baseweb="tab"]:hover { background: __LIGHT__; }
.stTabs [aria-selected="true"] {
  background: linear-gradient(120deg, __C1__, __C2__);
  box-shadow: 0 6px 14px rgba(__RGB__,.3);
}
.stTabs [aria-selected="true"] * { color: #fff !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

/* ---------- Buttons (3D press) and inputs ---------- */
[data-testid="stButton"] button, [data-testid="stDownloadButton"] button,
[data-testid="stFormSubmitButton"] button, [data-testid="stLinkButton"] a {
  border-radius: 12px; font-weight: 600; transition: all .15s ease;
}
[data-testid="stButton"] button:hover, [data-testid="stDownloadButton"] button:hover,
[data-testid="stLinkButton"] a:hover { border-color: __A1__; color: __ATEXT__;
                                       transform: translateY(-1px); }
button[kind="primary"], button[kind="primaryFormSubmit"],
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {
  background: linear-gradient(120deg, __A1__, __A2__) !important; border: none !important;
  color: #fff !important;
  box-shadow: 0 4px 0 rgba(0,0,0,.12), 0 10px 20px rgba(__ARGB__,.3) !important;
}
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover,
[data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 0 rgba(0,0,0,.12), 0 14px 24px rgba(__ARGB__,.35) !important;
}
button[kind="primary"]:active, button[kind="primaryFormSubmit"]:active,
[data-testid="stBaseButton-primary"]:active, [data-testid="stBaseButton-primaryFormSubmit"]:active {
  transform: translateY(2px);
  box-shadow: 0 1px 0 rgba(0,0,0,.12), 0 4px 10px rgba(__ARGB__,.3) !important;
}
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {
  border-radius: 12px !important;
}
[data-testid="stExpander"] details {
  border-radius: 14px; border: 1px solid #E6E9F2; background: #FAFBFF;
}
[data-testid="stAlert"] { border-radius: 14px; }
[data-testid="stForm"] { border-radius: 18px; background: #fff; border: 1px solid #E6E9F2; }
[data-testid="stImage"] img { border-radius: 12px; }

/* ---------- Pill pickers (radio buttons) ---------- */
[data-testid="stRadio"] [role="radiogroup"] { gap: .4rem; flex-wrap: wrap; }
[data-testid="stRadio"] [role="radiogroup"] > label {
  background: #fff; border: 1px solid #E2E8F0; padding: .4rem .85rem;
  border-radius: 999px; margin: 0 !important; transition: all .15s ease;
}
[data-testid="stRadio"] [role="radiogroup"] > label:hover { transform: translateY(-1px); }
[data-testid="stRadio"] [role="radiogroup"] > label:has(input:checked) {
  border-color: __A1__; background: rgba(__ARGB__, .08);
  box-shadow: 0 6px 14px rgba(__ARGB__,.18);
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
  .hero { padding: 1.3rem 1.2rem 1.2rem; border-radius: 20px; }
  .hero.photo { min-height: 11rem; }
  .hero-title { font-size: 1.5rem; }
  .hero-plane .mi { font-size: 2.3rem; }
  .route-code { font-size: 1.15rem; }
  .route-city { max-width: 6.5rem; }
}
"""

DARK_CSS = """
.stApp {
  background:
    radial-gradient(1100px 420px at 5% -10%, rgba(__RGB__,.28) 0%, transparent 60%),
    radial-gradient(900px 420px at 100% 0%, rgba(__ARGB__,.16) 0%, transparent 55%),
    #0B1220 !important;
}
.stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp [data-testid="stWidgetLabel"] { color: #E2E8F0; }
.stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stCaptionContainer"] p { color: #94A3B8 !important; }
.section-title, .day-title, .empty-title, .brand, .tile-value, .rc-title, .route-code,
.db-num, .bdg-name { color: #F1F5F9 !important; }
.section-sub, .tile-label, .day-sub, .empty-text, .brand-sub, .rc-text, .route-city,
.db-dow, .bdg-how { color: #94A3B8 !important; }
.tile { background: rgba(30,41,59,.72); border-color: rgba(148,163,184,.18);
        box-shadow: 0 8px 22px rgba(0,0,0,.35); }
.day-badge { background: #1E293B; box-shadow: 0 10px 22px rgba(0,0,0,.4), 0 3px 0 #0F172A; }
[class*="st-key-res_"], [class*="st-key-pend_"], [class*="st-key-act_"], .bdg {
  background: #111A2E; border-color: #1F2A44; box-shadow: 0 6px 18px rgba(0,0,0,.35);
}
[class*="st-key-pend_"] { background: #2A2112; }
.rc-time { background: #1E293B; color: #CBD5E1; }
.chip { background: #0F172A; border-color: #334155; color: #CBD5E1; }
.chip .mi { color: #94A3B8; }
.chip-conf { background: rgba(__RGB__,.18); border-color: rgba(__RGB__,.45); color: __SOFT__; }
.chip-conf .mi { color: __SOFT__; }
.route { background: linear-gradient(90deg, #0F172A, #111A2E); border-color: #334155; }
.route-line { border-top-color: #475569; }
.route-line .mi { background: #111A2E; }
.empty { background: rgba(17,26,46,.85); border-color: rgba(__RGB__,.45); }
.badge-review { background: rgba(245,158,11,.18); color: #FCD34D; }
.day-today { background: rgba(__ARGB__,.24); }
.bdg.locked .bdg-tag { background: #1E293B; color: #94A3B8; }
.stTabs [data-baseweb="tab-list"] { background: #111A2E; border-color: #1F2A44; }
.stTabs [data-baseweb="tab"] { color: #CBD5E1; }
.stTabs [data-baseweb="tab"]:hover { background: #1E293B; }
[data-testid="stSidebar"] { background: #0F172A; border-right-color: #1F2A44; }
[data-testid="stChatMessage"], [data-testid="stForm"] { background: #111A2E; border-color: #1F2A44; }
[data-testid="stExpander"] details { background: #0F172A; border-color: #1F2A44; }
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary * { color: #E2E8F0; }
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"],
[data-baseweb="select"] > div, [data-testid="stChatInput"] > div {
  background: #0F172A !important; border-color: #334155 !important;
}
[data-baseweb="input"] input, [data-baseweb="textarea"] textarea,
[data-baseweb="select"] div, [data-testid="stChatInput"] textarea {
  color: #E2E8F0 !important; -webkit-text-fill-color: #E2E8F0;
}
input::placeholder, textarea::placeholder { color: #64748B !important; -webkit-text-fill-color: #64748B; }
[data-testid="stBottom"] > div { background: #0B1220 !important; }
[data-testid="stFileUploaderDropzone"] { background: #0F172A; border-color: #334155; }
button[kind="secondary"], button[kind="secondaryFormSubmit"],
[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"],
[data-testid="stDownloadButton"] button, [data-testid="stLinkButton"] a {
  background: #111A2E !important; color: #E2E8F0 !important; border-color: #334155 !important;
}
[data-testid="stRadio"] [role="radiogroup"] > label { background: #111A2E; border-color: #334155; }
[data-testid="stRadio"] [role="radiogroup"] > label:has(input:checked) { background: rgba(__ARGB__,.18); }
[data-baseweb="popover"] ul, [data-baseweb="menu"] { background: #111A2E !important; }
[data-baseweb="popover"] li { color: #E2E8F0 !important; }
[data-testid="stCode"] pre, [data-testid="stCode"] code { background: #0F172A !important; color: #E2E8F0 !important; }
header[data-testid="stHeader"] button { color: #E2E8F0 !important; }
hr { border-color: #1F2A44 !important; }
"""

ANIM_CSS = """
@keyframes heroShift { 0% { background-position: 0 0, 0% 50%; }
                       50% { background-position: 0 0, 100% 50%; }
                       100% { background-position: 0 0, 0% 50%; } }
@keyframes fly { 0%, 100% { transform: translate(0, 0) rotate(45deg); }
                 50% { transform: translate(-14px, -9px) rotate(45deg); } }
@keyframes rise { from { opacity: 0; translate: 0 12px; } to { opacity: 1; translate: 0 0; } }
@keyframes bob { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-9px); } }
@keyframes pulse { 0% { box-shadow: 0 0 0 0 rgba(__ARGB__,.6); }
                   70% { box-shadow: 0 0 0 9px rgba(__ARGB__,0); }
                   100% { box-shadow: 0 0 0 0 rgba(__ARGB__,0); } }
@keyframes shine { from { transform: translateX(-150%) skewX(-20deg); }
                   to { transform: translateX(400%) skewX(-20deg); } }
.hero { animation: heroShift 16s ease infinite; }
.hero-plane { animation: fly 5s ease-in-out infinite; }
.hero-progress > div::after {
  content: ""; position: absolute; top: 0; left: 0; width: 35%; height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255,255,255,.9), transparent);
  animation: shine 2.8s ease-in-out infinite;
}
.tile, .day, .bdg, [class*="st-key-res_"], [class*="st-key-pend_"], [class*="st-key-act_"] {
  animation: rise .5s ease both;
}
.empty .bubble, .bdg:not(.locked) .bubble { animation: bob 3.2s ease-in-out infinite; }
.pulse { animation: pulse 1.8s infinite; }
@media (prefers-reduced-motion: reduce) {
  * { animation: none !important; transition: none !important; }
}
"""


def _fill(css):
    for key, value in PALETTE.items():
        css = css.replace(f"__{key.upper()}__", value)
    return css


def _type_rules():
    return "".join(f'[class*="st-key-res_{t}_"]{{border-left:6px solid {c} !important;}}'
                   for t, c in TYPE_COLORS.items())


def apply_theme(dark=False):
    """Load fonts, icons, styles and animations. Call once, after st.set_page_config."""
    css = _fill(BASE_CSS) + _type_rules()
    if dark:
        css += _fill(DARK_CSS)
    if ANIMATIONS:
        css += _fill(ANIM_CSS)
    st.markdown("<style>" + css + "</style>", unsafe_allow_html=True)


def esc(s):
    """Make text safe to put inside HTML (also removes line breaks and $ signs)."""
    text = html.escape(str(s if s is not None else ""))
    return text.replace("\n", " ").replace("\r", " ").replace("$", "&#36;")


def _safe_url(url):
    """Only allow plain web links in image backgrounds."""
    url = str(url or "").strip()
    if not re.match(r"^https?://", url, re.I):
        return ""
    url = (url.replace("(", "%28").replace(")", "%29").replace("'", "%27")
              .replace('"', "%22").replace(" ", "%20").replace("$", "%24"))
    if re.search(r"[<>\\\s]", url):
        return ""
    return html.escape(url, quote=True)


def icon(name, extra=""):
    """A Material icon (e.g. 'flight') or, if not a plain name, an emoji."""
    name = str(name or "")
    if _MATERIAL.match(name):
        return f'<span class="mi {extra}">{name}</span>'
    return f'<span class="emo">{esc(name)}</span>'


def _bubble(name, color=None, size="", accent=False):
    cls = "bubble" + (" accent" if accent else "") + (f" {size}" if size else "")
    style = ""
    if color:
        style = (f' style="background:linear-gradient(145deg,{color}B3,{color});'
                 f'box-shadow:0 8px 16px {color}59,inset 0 2px 0 rgba(255,255,255,.35),'
                 f'inset 0 -3px 0 rgba(0,0,0,.15)"')
    return f'<div class="{cls}"{style}>{icon(name)}</div>'


def type_of(r):
    t = str(r.get("type") or "other").lower()
    return t if t in TYPE_COLORS else "other"


def _show(markup):
    st.markdown(markup, unsafe_allow_html=True)


def _chip(name, text, extra=""):
    return f'<span class="chip {extra}">{icon(name)} {esc(text)}</span>'


def _route(location):
    """'Delhi (DEL) → London (LHR)' -> [('DEL', 'Delhi'), ('LHR', 'London')]"""
    parts = [p.strip() for p in re.split(r"→|->", str(location or "")) if p.strip()]
    if len(parts) != 2:
        return None
    ends = []
    for p in parts:
        m = re.search(r"\(([A-Za-z0-9]{2,5})\)", p)
        city = re.sub(r"\s*\([^)]*\)", "", p).strip()
        ends.append((m.group(1).upper(), city) if m else (city[:14], ""))
    return ends


def hero(title, subtitle="", chips=(), progress=None, cover=None):
    """Big banner. progress = (percent 0-100, label) or None. cover = photo link or None."""
    chip_html = "".join(f'<span class="hero-chip">{esc(c)}</span>' for c in chips if c)
    prog = ""
    if progress is not None:
        pct = max(0, min(100, int(progress[0])))
        prog = (f'<div class="hero-progress-label">{esc(progress[1])}</div>'
                f'<div class="hero-progress"><div style="width:{pct}%"></div></div>')
    url = _safe_url(cover)
    cls, style, credit = "hero", "", ""
    if url:
        cls += " photo"
        style = (f' style="background-image:linear-gradient(115deg, rgba(15,23,42,.82) 0%, '
                 f'rgba({PALETTE["rgb"]},.55) 55%, rgba(15,23,42,.20) 100%), url(\'{url}\');"')
        if "wikimedia" in url or "wikipedia" in url:
            credit = '<div class="hero-credit">Photo: Wikimedia Commons</div>'
    _show(f'<div class="{cls}"{style}><div class="hero-plane">{icon("flight")}</div>'
          f'<div class="hero-inner"><div class="hero-title">{esc(title)}</div>'
          f'<div class="hero-sub">{esc(subtitle)}</div>'
          f'<div class="hero-chips">{chip_html}</div>{prog}</div>{credit}</div>')


def stat_tiles(tiles):
    """tiles: list of (icon name or emoji, label, value)"""
    inner = "".join(
        f'<div class="tile">{_bubble(i, accent=(n % 2 == 1))}<div>'
        f'<div class="tile-label">{esc(l)}</div><div class="tile-value">{esc(v)}</div>'
        f'</div></div>' for n, (i, l, v) in enumerate(tiles))
    _show(f'<div class="tiles">{inner}</div>')


def badge_grid(items):
    """items: list of (icon, name, how to earn, earned?)"""
    cards = ""
    for symbol, name, how, ok in items:
        tag = ('<span class="bdg-tag">✓ EARNED</span>' if ok
               else '<span class="bdg-tag">🔒 LOCKED</span>')
        cards += (f'<div class="bdg{"" if ok else " locked"}">{_bubble(symbol, accent=ok)}'
                  f'<div class="bdg-name">{esc(name)}</div>'
                  f'<div class="bdg-how">{esc(how)}</div>{tag}</div>')
    _show(f'<div class="bdgs">{cards}</div>')


def day_header(d, sub="", is_today=False):
    if d:
        badge = (f'<div class="day-badge{" today" if is_today else ""}">'
                 f'<div class="db-top">{d.strftime("%b").upper()}</div>'
                 f'<div class="db-num">{d.day}</div>'
                 f'<div class="db-dow">{d.strftime("%a").upper()}</div></div>')
        title = f'{d.strftime("%A")}, {d.day} {d.strftime("%B %Y")}'
    else:
        badge = ('<div class="day-badge"><div class="db-top">DATE</div>'
                 '<div class="db-num">?</div><div class="db-dow">&nbsp;</div></div>')
        title = "No date"
    today = '<span class="day-today"><span class="pulse"></span>TODAY</span>' if is_today else ""
    _show(f'<div class="day">{badge}<div><div class="day-title">{esc(title)}{today}</div>'
          f'<div class="day-sub">{esc(sub)}</div></div></div>')


def res_card_html(r, icon_unused=None, review=False):
    """HTML for one booking card (boarding-pass style for transport)."""
    t = type_of(r)
    color = TYPE_COLORS[t]
    symbol = TYPE_SYMBOLS[t]
    top = (f'<span class="rc-type" style="background:{color}1F;color:{color}">'
           f'{t.upper()}</span>')
    if review:
        top += f'<span class="rc-time">{icon("event")} {esc(r.get("start_date") or "no date")}</span>'
    if r.get("start_time"):
        top += f'<span class="rc-time">{icon("schedule")} {esc(r["start_time"])}</span>'
    if review:
        top += '<span class="badge-review">NEEDS REVIEW</span>'

    route = _route(r.get("location")) if t in TRANSPORT else None
    route_html = ""
    if route:
        (a, a_city), (b, b_city) = route
        route_html = (f'<div class="route"><div class="route-end"><div class="route-code">{esc(a)}</div>'
                      f'<div class="route-city">{esc(a_city)}</div></div>'
                      f'<div class="route-line" style="color:{color}">'
                      f'{icon(symbol, "rot" if t == "flight" else "")}</div>'
                      f'<div class="route-end right"><div class="route-code">{esc(b)}</div>'
                      f'<div class="route-city">{esc(b_city)}</div></div></div>')

    chips = []
    if r.get("end_date") or r.get("end_time"):
        chips.append(_chip("event_available",
                           f"Until {r.get('end_date') or ''} {r.get('end_time') or ''}".strip()))
    if r.get("location") and not route:
        chips.append(_chip("location_on", r["location"]))
    if r.get("provider"):
        chips.append(_chip("business", r["provider"]))
    if r.get("confirmation_number"):
        chips.append(_chip("confirmation_number", r["confirmation_number"], "chip-conf"))
    return (f'<div class="rc">{_bubble(symbol, color)}<div class="rc-body">'
            f'<div class="rc-top">{top}</div>'
            f'<div class="rc-title">{esc(r.get("title") or "Reservation")}</div>'
            f'{route_html}<div class="rc-meta">{"".join(chips)}</div></div></div>')


def activity_html(a, icon_unused, cat, sdate):
    """HTML for one 'Things to do' suggestion card."""
    symbol = ACTIVITY_SYMBOLS.get(cat, "local_activity")
    top = (f'<span class="rc-type" style="background:{PALETTE["a1"]}26;'
           f'color:{PALETTE["atext"]}">{esc(cat.upper())}</span>')
    if a.get("book_ahead") is True:
        top += '<span class="badge-review">BOOK AHEAD</span>'
    chips = []
    if a.get("place"):
        chips.append(_chip("location_on", a["place"]))
    if sdate:
        chips.append(_chip("event", f"{sdate:%a %d %b}"))
    if a.get("best_time"):
        chips.append(_chip("wb_sunny", a["best_time"]))
    if a.get("duration_hours"):
        chips.append(_chip("timer", f"about {a['duration_hours']} h"))
    if a.get("approx_cost"):
        chips.append(_chip("payments", a["approx_cost"]))
    body = ""
    if a.get("description"):
        body += f'<div class="rc-text">{esc(a["description"])}</div>'
    if a.get("why"):
        body += f'<div class="rc-text"><i>{icon("auto_awesome")} {esc(a["why"])}</i></div>'
    if a.get("tip"):
        body += f'<div class="rc-text">{icon("lightbulb")} <b>Tip:</b> {esc(a["tip"])}</div>'
    return (f'<div class="rc">{_bubble(symbol, accent=True)}<div class="rc-body">'
            f'<div class="rc-top">{top}</div>'
            f'<div class="rc-title">{esc(a.get("name") or "Activity")}</div>'
            f'{body}<div class="rc-meta">{"".join(chips)}</div></div></div>')


def section(title, sub="", icon_name=None):
    sub_html = f'<div class="section-sub">{esc(sub)}</div>' if sub else ""
    bubble = _bubble(icon_name, size="sm") if icon_name else ""
    _show(f'<div class="section">{bubble}<div><div class="section-title">{esc(title)}</div>'
          f'{sub_html}</div></div>')


def empty(icon_name, title, text=""):
    _show(f'<div class="empty">{_bubble(icon_name, size="lg", accent=True)}'
          f'<div class="empty-title">{esc(title)}</div>'
          f'<div class="empty-text">{esc(text)}</div></div>')


def sidebar_brand():
    _show(f'<div class="brand-row">{_bubble("luggage")}<div>'
          f'<div class="brand">Travel Organizer</div>'
          f'<div class="brand-sub">All your bookings, day by day</div></div></div>')
