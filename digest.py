# ============================================================
#  digest.py - the morning email digest.
#  Builds a daily summary of a trip and sends it from the trip
#  Gmail. Used by app.py (settings + test) and send_digest.py
#  (run every hour by GitHub Actions). No Claude, so it's free.
# ============================================================
import html
import re
import smtplib
from datetime import timedelta
from email.message import EmailMessage
from email.utils import formataddr

import core

DEFAULT_APP_URL = "https://raj-travel-organizer.streamlit.app"   # used if the APP_URL secret is missing
SMTP_HOST = "smtp.gmail.com"
SEND_WINDOW_HOURS = 8        # if GitHub is late, still send up to 8 hours after the chosen time

TEAL, TEAL_DARK, CORAL = "#0D9488", "#0F766E", "#F25F4C"
TYPE_COLORS = {"flight": "#3B82F6", "hotel": "#8B5CF6", "car": "#F59E0B",
               "train": "#10B981", "bus": "#14B8A6", "activity": "#EC4899",
               "restaurant": "#F97316", "cruise": "#0EA5E9", "other": "#64748B"}
EMAIL_RE = re.compile(r"^[^@\s,;]+@[^@\s,;]+\.[^@\s,;]+$")


# ============================================================
#  SMALL HELPERS
# ============================================================
def _e(s):
    return html.escape(str(s if s is not None else ""))


def _hour_label(h):
    return "12:00 pm" if h == 12 else f"{h}:00 am"


def parse_emails(text):
    """'a@x.com, b@y.com' -> (['a@x.com', 'b@y.com'], [things that aren't emails])"""
    found = [e.strip() for e in re.split(r"[,;\s]+", str(text or "")) if e.strip()]
    good = [e for e in found if EMAIL_RE.match(e)]
    bad = [e for e in found if not EMAIL_RE.match(e)]
    return list(dict.fromkeys(good)), bad


def _is_trip_inbox(addr):
    """True if the address is the trip Gmail itself (with or without +code)."""
    me = core.setting("EMAIL_ADDRESS").strip().lower()
    a = str(addr or "").strip().lower()
    if "@" not in me or "@" not in a:
        return False
    mu, md = me.split("@", 1)
    au, ad = a.split("@", 1)
    return ad == md and au.split("+", 1)[0].replace(".", "") == mu.replace(".", "")


def trip_link(trip):
    base = (core.setting("APP_URL") or DEFAULT_APP_URL).strip().rstrip("/")
    return f"{base}/?trip={trip['id']}"


def trip_window(rows):
    dated = [r for r in rows if core.parse_date(r.get("start_date"))]
    if not dated:
        return None, None
    first = min(core.parse_date(r["start_date"]) for r in dated)
    last = max(core.parse_date(r.get("end_date")) or core.parse_date(r["start_date"])
               for r in dated)
    return first, last


def day_rows(rows, day):
    iso = day.isoformat()
    return [r for r in rows if str(r.get("start_date") or "")[:10] == iso]


def _type(r):
    t = (r.get("type") or "other").lower()
    return t if t in TYPE_COLORS else "other"


# ============================================================
#  WEATHER FOR A DAY (free Open-Meteo service)
# ============================================================
def place_for_day(rows, day):
    """Where the traveller is that day: hotel, else a booking that day, else the latest one."""
    pts = [r for r in rows if r.get("latitude") is not None and r.get("longitude") is not None
           and core.parse_date(r.get("start_date"))]
    for r in pts:
        if _type(r) in ("hotel", "cruise"):
            s = core.parse_date(r["start_date"])
            e = core.parse_date(r.get("end_date")) or s
            if s <= day <= e:
                return r
    same = [r for r in pts if core.parse_date(r["start_date"]) == day]
    if same:
        return same[0]
    before = [r for r in pts if core.parse_date(r["start_date"]) < day]
    return before[-1] if before else None


def weather_text(rows, day):
    r = place_for_day(rows, day)
    if not r:
        return ""
    try:
        fc = core.fetch_forecast(round(float(r["latitude"]), 2),
                                 round(float(r["longitude"]), 2)).get(day.isoformat())
    except Exception:
        return ""
    if not fc or fc.get("tmax") is None or fc.get("tmin") is None:
        return ""
    place = re.split(r"→|->", r.get("location") or "")[0].strip()[:40]
    rain = f", {fc['rain']}% chance of rain" if fc.get("rain") is not None else ""
    return (f"{core.weather_icon(fc.get('code'))} {round(fc['tmax'])}° / "
            f"{round(fc['tmin'])}°C{rain} · {place}")


# ============================================================
#  BUILDING THE EMAIL
# ============================================================
def _status(rows, day):
    first, last = trip_window(rows)
    if not first:
        return "No dates yet"
    if day < first:
        n = (first - day).days
        return "Your trip starts tomorrow! 🎒" if n == 1 else f"Your trip starts in {n} days"
    if day <= last:
        return f"Day {(day - first).days + 1} of {(last - first).days + 1}"
    return "Trip finished. Welcome home! 🏡"


def _groups(rows, day):
    today = day_rows(rows, day)
    ending = [r for r in rows if _type(r) in ("hotel", "car", "cruise")
              and core.parse_date(r.get("end_date")) == day
              and core.parse_date(r.get("start_date")) != day]
    staying = []
    for r in rows:
        if _type(r) not in ("hotel", "cruise"):
            continue
        s, e = core.parse_date(r.get("start_date")), core.parse_date(r.get("end_date"))
        if s and e and s < day < e:
            staying.append(r)
    return today, ending, staying


def _item_html(r, when=None):
    t = _type(r)
    color = TYPE_COLORS[t]
    icon = core.TYPE_ICONS.get(t, "📌")
    when = when or r.get("start_time") or "All day"
    lines = []
    if r.get("location"):
        lines.append(f"📍 {_e(r['location'])}")
    if r.get("provider"):
        lines.append(f"🏢 {_e(r['provider'])}")
    if r.get("end_time") or r.get("end_date"):
        lines.append(f"⏳ Until {_e(r.get('end_date') or '')} {_e(r.get('end_time') or '')}")
    if r.get("confirmation_number"):
        lines.append(f"🔖 Confirmation: <b>{_e(r['confirmation_number'])}</b>")
    return (f'<div style="border:1px solid #E2E8F0;border-left:5px solid {color};'
            f'border-radius:12px;padding:12px 14px;margin:0 0 10px;background:#FFFFFF;">'
            f'<div style="font-size:12px;font-weight:700;color:{color};letter-spacing:.4px;">'
            f'{icon} {_e(t.upper())} · {_e(when)}</div>'
            f'<div style="font-size:16px;font-weight:700;color:#0F172A;margin:4px 0 6px;">'
            f'{_e(r.get("title") or "Reservation")}</div>'
            f'<div style="font-size:13px;color:#475569;line-height:1.6;">{"<br>".join(lines)}</div>'
            f'</div>')


def _item_text(r, when=None):
    t = _type(r)
    parts = [f"- {when or r.get('start_time') or 'All day'} · {t.upper()} · "
             f"{r.get('title') or 'Reservation'}"]
    if r.get("location"):
        parts.append(f"    Where: {r['location']}")
    if r.get("confirmation_number"):
        parts.append(f"    Confirmation: {r['confirmation_number']}")
    return "\n".join(parts)


def _section_html(title, body):
    return (f'<div style="margin:22px 0 8px;font-size:13px;font-weight:700;color:{TEAL_DARK};'
            f'text-transform:uppercase;letter-spacing:1px;">{_e(title)}</div>{body}')


def _note_html(text):
    return (f'<div style="border:1px dashed #99F6E4;border-radius:12px;padding:12px 14px;'
            f'color:#475569;font-size:14px;background:#F0FDFA;">{text}</div>')


def build_digest(trip, rows, day, pending_count=0):
    """Returns (subject, plain_text, html) for one day of a trip."""
    name = trip.get("name") or "Your trip"
    status = _status(rows, day)
    today, ending, staying = _groups(rows, day)
    tomorrow = day + timedelta(days=1)
    next_items = day_rows(rows, tomorrow)
    weather = weather_text(rows, day)
    link = trip_link(trip)

    n = len(today)
    if n:
        subject = f"☀️ {name} · {day:%a %d %b}: {n} booking{'s' if n != 1 else ''} today"
    else:
        subject = f"☀️ {name} · {day:%a %d %b}: {status}"

    # ----- HTML -----
    body = []
    body.append(
        f'<div style="background:{TEAL};background-image:linear-gradient(120deg,{TEAL_DARK},'
        f'{TEAL},#2DD4BF);border-radius:18px;padding:22px 24px;color:#FFFFFF;">'
        f'<div style="font-size:13px;opacity:.9;">Good morning! ☀️ {day:%A %d %B %Y}</div>'
        f'<div style="font-size:24px;font-weight:800;margin:4px 0 6px;">✈️ {_e(name)}</div>'
        f'<div style="display:inline-block;background:rgba(255,255,255,.2);border-radius:999px;'
        f'padding:4px 12px;font-size:13px;font-weight:600;">{_e(status)}</div>'
        + (f'<div style="margin-top:10px;font-size:14px;">{_e(weather)}</div>' if weather else "")
        + '</div>')

    if today:
        body.append(_section_html("📅 Today", "".join(_item_html(r) for r in today)))
    else:
        body.append(_section_html("📅 Today", _note_html(
            "🌴 Nothing booked today. A free day to explore! Open <b>Assistant → Things to do</b> "
            "in the app for ideas.")))
    if ending:
        body.append(_section_html("🧳 Check-out today",
                                  "".join(_item_html(r, f"Ends {r.get('end_time') or 'today'}")
                                          for r in ending)))
    if staying:
        body.append(_section_html("🛏️ Tonight you're staying at",
                                  "".join(_item_html(r, "Tonight") for r in staying)))
    body.append(_section_html(
        f"🔭 Tomorrow · {tomorrow:%a %d %b}",
        "".join(_item_html(r) for r in next_items) if next_items
        else _note_html("Nothing booked yet.")))
    if pending_count:
        body.append(
            f'<div style="margin-top:18px;background:#FFFBEB;border:1px solid #FCD34D;'
            f'border-radius:12px;padding:12px 14px;color:#92400E;font-size:14px;">'
            f'📥 {pending_count} emailed booking(s) are waiting for your review in the app.</div>')
    body.append(
        f'<div style="text-align:center;margin:26px 0 10px;">'
        f'<a href="{_e(link)}" style="background:{CORAL};color:#FFFFFF;text-decoration:none;'
        f'font-weight:700;padding:12px 24px;border-radius:12px;display:inline-block;">'
        f'Open my trip →</a></div>')
    body.append(
        '<div style="color:#94A3B8;font-size:12px;text-align:center;line-height:1.6;'
        'margin-top:18px;">Sent by your Travel Organizer. Times are local times as shown on '
        'each booking.<br>This is an automatic email, please don\'t reply. To stop it, open the '
        'app → sidebar → Morning digest → turn it off.</div>')
    html_body = (f'<div style="background:#F7F8FC;padding:24px 12px;font-family:Arial,'
                 f'Helvetica,sans-serif;"><div style="max-width:600px;margin:0 auto;">'
                 f'{"".join(body)}</div></div>')

    # ----- Plain text (for email apps that don't show HTML) -----
    t = [f"Good morning! {day:%A %d %B %Y}", f"{name} · {status}"]
    if weather:
        t.append(weather)
    t += ["", "TODAY"]
    t += [_item_text(r) for r in today] or ["- Nothing booked today. A free day to explore!"]
    if ending:
        t += ["", "CHECK-OUT TODAY"] + [_item_text(r, "Ends") for r in ending]
    if staying:
        t += ["", "TONIGHT YOU'RE STAYING AT"] + [_item_text(r, "Tonight") for r in staying]
    t += ["", f"TOMORROW ({tomorrow:%a %d %b})"]
    t += [_item_text(r) for r in next_items] or ["- Nothing booked yet."]
    if pending_count:
        t += ["", f"{pending_count} emailed booking(s) are waiting for your review."]
    t += ["", f"Open your trip: {link}"]
    return subject, "\n".join(t), html_body


# ============================================================
#  SENDING
# ============================================================
def send_email(recipients, subject, text, html_body):
    sender = core.setting("EMAIL_ADDRESS").strip()
    password = core.setting("EMAIL_APP_PASSWORD").replace(" ", "")
    if not sender or not password:
        raise RuntimeError("EMAIL_ADDRESS / EMAIL_APP_PASSWORD are not set.")
    with smtplib.SMTP_SSL(SMTP_HOST, 465, timeout=30) as smtp:
        smtp.login(sender, password)
        for to in recipients:           # one email per person, so addresses stay private
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = formataddr(("Travel Organizer", sender))
            msg["To"] = to
            msg.set_content(text)
            msg.add_alternative(html_body, subtype="html")
            smtp.send_message(msg)


def send_digest(trip, rows, day, recipients, pending_count=0):
    """Build and send one digest. Returns the list of addresses it was sent to."""
    recipients = [r for r in recipients if not _is_trip_inbox(r)]
    if not recipients:
        raise RuntimeError("No valid recipients. The trip inbox itself can't receive the digest.")
    subject, text, html_body = build_digest(trip, rows, day, pending_count)
    send_email(recipients, subject, text, html_body)
    return recipients


def save_settings(trip_id, enabled, emails, hour):
    core.db().table("trips").update({
        "digest_enabled": bool(enabled), "digest_emails": emails or None,
        "digest_hour": int(hour)}).eq("id", trip_id).execute()


# ============================================================
#  SCHEDULED RUN (called every hour by GitHub Actions)
# ============================================================
def run_scheduled():
    now = core.now_local()
    today = now.date()
    trips = (core.db().table("trips").select("*").eq("digest_enabled", True)
             .execute().data or [])
    result = {"checked": len(trips), "sent": 0, "errors": 0, "messages": []}
    for t in trips:
        try:
            if str(t.get("digest_last_sent") or "")[:10] == today.isoformat():
                continue                                    # already sent today
            hour = int(t.get("digest_hour") or 7)
            if not (hour <= now.hour < hour + SEND_WINDOW_HOURS):
                continue                                    # not time yet (or too late today)
            recipients, _ = parse_emails(t.get("digest_emails"))
            if not recipients:
                continue
            all_rows = core.load_reservations(t["id"])
            rows = [r for r in all_rows if r.get("status") != core.PENDING]
            pending = len(all_rows) - len(rows)
            first, last = trip_window(rows)
            if not first or not (first - timedelta(days=1) <= today <= last):
                continue                                    # trip not on (yet)
            send_digest(t, rows, today, recipients, pending)
            core.db().table("trips").update({"digest_last_sent": today.isoformat()}) \
                .eq("id", t["id"]).execute()
            result["sent"] += 1
        except Exception as e:
            result["errors"] += 1
            result["messages"].append(f"{type(e).__name__}: {e}")
    return result


# ============================================================
#  SETTINGS IN THE APP SIDEBAR (used by app.py)
# ============================================================
def controls(trip, rows, pending_count=0):
    import streamlit as st

    tid = trip["id"]
    st.caption("Every morning of the trip, an email with the day's bookings, the weather and "
               "a peek at tomorrow. It starts the day before the trip.")
    hours = list(range(5, 13))
    current = int(trip.get("digest_hour") or 7)
    with st.form(f"digest_form_{tid}"):
        enabled = st.toggle("Send the morning digest", value=bool(trip.get("digest_enabled")),
                            key=f"dg_on_{tid}")
        emails = st.text_area("Send to", value=trip.get("digest_emails") or "",
                              key=f"dg_em_{tid}", height=80,
                              placeholder="me@gmail.com, partner@gmail.com",
                              help="One or more email addresses, separated by commas.")
        hour = st.selectbox("Around", hours, index=hours.index(current) if current in hours else 2,
                            key=f"dg_hr_{tid}", format_func=_hour_label)
        submitted = st.form_submit_button("💾 Save", type="primary", use_container_width=True)
    if submitted:
        good, bad = parse_emails(emails)
        skipped = [g for g in good if _is_trip_inbox(g)]
        good = [g for g in good if not _is_trip_inbox(g)]
        if bad:
            st.error("These don't look like email addresses: " + ", ".join(bad))
        elif enabled and not good:
            st.error("Please add at least one email address (not the trip inbox).")
        else:
            try:
                save_settings(tid, enabled, ", ".join(good), hour)
                trip.update(digest_enabled=enabled, digest_emails=", ".join(good),
                            digest_hour=hour)
                if skipped:
                    st.warning("The trip inbox address was removed. It can't receive the digest.")
                st.success(f"Saved! The digest will arrive around {_hour_label(hour)} "
                           f"({core.local_tz()} time)." if enabled
                           else "Saved. The morning digest is off.")
            except Exception as e:
                st.error(f"Couldn't save: {e}")

    if st.button("📨 Send a test now", key=f"dg_test_{tid}", use_container_width=True):
        good, _ = parse_emails(st.session_state.get(f"dg_em_{tid}", ""))
        if not good:
            st.warning("Type at least one email address above and click Save first.")
        else:
            try:
                with st.spinner("Sending…"):
                    sent = send_digest(trip, rows, core.today_local(), good, pending_count)
                st.success(f"Sent to {len(sent)} address(es). Check the inbox (and the spam folder).")
            except Exception as e:
                st.error(f"Couldn't send: {e}")
    if trip.get("digest_last_sent"):
        st.caption(f"Last digest sent: {trip['digest_last_sent']}")
