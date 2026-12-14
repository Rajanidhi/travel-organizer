# ============================================================
#  extras.py - cover photos, travel stats and badges.
#  None of this uses Claude, so it costs nothing.
# ============================================================
import json
import math
import re
import urllib.parse
import urllib.request

import core

WIKI_API = "https://en.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "TravelOrganizer/1.0 (personal trip planner)"}
TRANSPORT = ("flight", "train", "bus", "cruise")
EARTH_KM = 40075


# ============================================================
#  COVER PHOTOS (free, from Wikipedia)
# ============================================================
def city_of(label):
    """'4 Rue Scribe, 75009 Paris, France' -> 'Paris';  'Delhi (DEL)' -> 'Delhi'"""
    text = re.sub(r"\s*\([^)]*\)", "", str(label or ""))
    parts = [p.strip() for p in text.split(",") if p.strip()]
    if not parts:
        return ""
    pick = parts[-2] if len(parts) >= 3 else parts[0]
    pick = re.sub(r"\d+", "", pick).strip(" -")
    return pick or parts[0]


def main_destination(places):
    """The place where the traveller stays longest (from core.trip_places)."""
    if not places:
        return ""

    def stay(p):
        return (p["last"] - p["first"]).days if p.get("first") and p.get("last") else 0

    return max(places, key=stay)["label"]


def find_cover_photos(query, limit=8):
    """Search Wikipedia for photos of a place. Returns a list of image links."""
    q = re.sub(r"\s*\([^)]*\)", "", str(query or "")).strip()
    if not q:
        return []
    params = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": q, "gsrlimit": limit, "gsrnamespace": 0,
        "prop": "pageimages", "piprop": "thumbnail", "pithumbsize": 1600})
    req = urllib.request.Request(WIKI_API + "?" + params, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode())
    pages = sorted(((data.get("query") or {}).get("pages") or {}).values(),
                   key=lambda p: p.get("index", 99))
    urls = []
    for p in pages:
        src = (p.get("thumbnail") or {}).get("source", "")
        # Skip maps, flags and logos (usually SVG drawings)
        if src and not src.lower().endswith((".svg", ".svg.png")) and src not in urls:
            urls.append(src)
    return urls[:6]


def set_trip_cover(trip_id, url):
    """Save (or remove, with url=None) the cover photo of a trip."""
    url = (url or "").strip() or None
    if url and not re.match(r"^https?://", url, re.I):
        raise ValueError("Please paste a full image link starting with https://")
    core.db().table("trips").update({"cover_url": url}).eq("id", trip_id).execute()


# ============================================================
#  DISTANCE
# ============================================================
def haversine_km(a, b):
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 6371 * 2 * math.asin(math.sqrt(h))


def route_km(rows):
    """Straight-line distance between the stops, in travel order."""
    pts = [(float(r["latitude"]), float(r["longitude"])) for r in rows
           if r.get("latitude") is not None and r.get("longitude") is not None]
    return sum(haversine_km(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


# ============================================================
#  TRIP STATS AND BADGES
# ============================================================
def trip_stats(rows):
    types = {}
    for r in rows:
        t = (r.get("type") or "other").lower()
        types[t] = types.get(t, 0) + 1

    dated = [r for r in rows if core.parse_date(r.get("start_date"))]
    days = 0
    if dated:
        first = min(core.parse_date(r["start_date"]) for r in dated)
        last = max(core.parse_date(r.get("end_date")) or core.parse_date(r["start_date"])
                   for r in dated)
        days = (last - first).days + 1

    nights = 0
    for r in rows:
        if (r.get("type") or "").lower() == "hotel":
            s, e = core.parse_date(r.get("start_date")), core.parse_date(r.get("end_date"))
            if s and e and e > s:
                nights += (e - s).days

    times = (core.parse_time(r.get("start_time")) for r in rows
             if (r.get("type") or "").lower() in TRANSPORT)
    hours = [t.hour for t in times if t]
    facts = core.trip_facts(rows)
    has_refs = any((r.get("type") or "").lower() in ("flight", "hotel", "train", "car", "cruise")
                   for r in rows)
    return {"bookings": len(rows), "types": types, "days": days, "nights": nights,
            "places": len(core.trip_places(rows)), "km": route_km(rows),
            "early": any(5 <= h < 7 for h in hours),
            "late": any(h >= 22 or h < 5 for h in hours),
            "no_gaps": bool(facts) and days > 1
                       and not facts.get("nights_without_accommodation"),
            "all_refs": has_refs and not facts.get("bookings_without_confirmation_number")}


def badges(s):
    """List of (icon, name, how to earn it, earned?)"""
    t = s["types"]
    return [
        ("flight", "Frequent Flyer", "Take 4 or more flights", t.get("flight", 0) >= 4),
        ("public", "Globetrotter", "Travel 5,000 km or more", s["km"] >= 5000),
        ("explore", "Explorer", "Visit 3 or more places", s["places"] >= 3),
        ("train", "Rail Rider", "Take 2 or more trains", t.get("train", 0) >= 2),
        ("directions_car", "Road Tripper", "Rent a car", t.get("car", 0) >= 1),
        ("directions_boat", "Sea Legs", "Book a cruise or boat trip", t.get("cruise", 0) >= 1),
        ("restaurant", "Foodie", "Book 3 or more restaurants", t.get("restaurant", 0) >= 3),
        ("local_activity", "Adventurer", "Book 3 or more activities", t.get("activity", 0) >= 3),
        ("hotel", "Comfort Seeker", "Stay 7 or more hotel nights", s["nights"] >= 7),
        ("wb_twilight", "Early Bird", "Depart between 5 and 7 am", s["early"]),
        ("bedtime", "Night Owl", "Take a red-eye (10 pm - 5 am)", s["late"]),
        ("date_range", "Long Haul", "Plan a trip of 14 days or more", s["days"] >= 14),
        ("verified", "Planner Pro", "Every booking has a confirmation number", s["all_refs"]),
        ("king_bed", "Sleep Sorted", "A place to sleep every night", s["no_gaps"]),
    ]


def lifetime():
    """Totals across every trip (confirmed bookings only)."""
    rows = [r for r in core._all_rows("reservations") if r.get("status") != core.PENDING]
    by_trip = {}
    for r in rows:
        by_trip.setdefault(r.get("trip_id"), []).append(r)
    km, places = 0.0, set()
    for trip_rows in by_trip.values():
        trip_rows.sort(key=lambda r: (r.get("start_date") or "9999-12-31",
                                      r.get("start_time") or ""))
        km += route_km(trip_rows)
        places.update(core._norm(p["label"]) for p in core.trip_places(trip_rows))
    flights = sum(1 for r in rows if (r.get("type") or "").lower() == "flight")
    return {"trips": len(by_trip), "bookings": len(rows), "flights": flights,
            "km": km, "places": len(places)}
