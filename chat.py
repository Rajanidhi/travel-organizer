# ============================================================
#  chat.py - "Chat with Claude" on the Assistant page.
#  Longer answers, an automatic retry if the answer comes back
#  empty, and no empty messages saved in the chat history.
#  Optional secret: CHAT_MODEL = "haiku" (cheaper) or "sonnet".
# ============================================================
import streamlit as st

import core
import ui

MAX_TOKENS = 4000          # room for long answers such as a trip summary
MAX_HISTORY = 20           # only the last 20 messages are sent to Claude
QUICK_QUESTIONS = [
    ("📝 Summarize my trip", "Summarize my trip day by day in a short, clear overview."),
    ("📅 What's on tomorrow?", "What do I have planned tomorrow?"),
    ("⚠️ Any problems in my plan?", "Are there any problems or gaps in my plan?"),
]


def _model():
    if core.setting("CHAT_MODEL", "sonnet").strip().lower() == "haiku":
        return core.fast_model()
    return core.main_model()


def _text_of(response):
    return "".join(getattr(b, "text", "") or "" for b in response.content
                   if getattr(b, "type", "") == "text")


def _clean(history):
    """Remove empty messages (Claude refuses a history that contains them)."""
    out = [m for m in history if str(m.get("content") or "").strip()]
    while out and out[0]["role"] != "user":      # must start with a question
        out.pop(0)
    return out


def _system(trip, rows):
    return ("You are a friendly, helpful travel assistant inside a travel organizer app.\n"
            + core.trip_context(trip["name"], rows)
            + "Use these bookings to answer accurately and concisely. Use short headings and "
              "bullet points for longer answers. Point out conflicts, tight connections or "
              "missing hotel nights if you notice them. You may also give general travel advice.")


def _answer(trip, rows, history, meter):
    """Stream the answer. If it comes back empty, ask again with the faster model."""
    system = _system(trip, rows)
    messages = history[-MAX_HISTORY:]
    reply = ""
    try:
        with core.claude().messages.stream(model=_model(), max_tokens=MAX_TOKENS,
                                           system=system, messages=messages) as stream:
            reply = st.write_stream(stream.text_stream)
            final = stream.get_final_message()
        core.record_usage(meter, final.model, final.usage, final.stop_reason)
    except Exception as e:
        st.error(f"Claude error: {e}")
        return ""
    if isinstance(reply, list):
        reply = "".join(str(x) for x in reply)
    reply = str(reply or "")
    if reply.strip():
        return reply

    # Empty answer: try once more with the faster model (no streaming)
    try:
        with st.spinner("Trying again…"):
            response = core.claude().messages.create(
                model=core.fast_model(), max_tokens=MAX_TOKENS,
                system=system, messages=messages)
        core.record_usage(meter, response.model, response.usage, response.stop_reason)
        reply = _text_of(response)
    except Exception as e:
        st.error(f"Claude error: {e}")
        return ""
    if reply.strip():
        st.markdown(reply)
    return reply


def chat_view(trip, rows):
    trip_id = trip["id"]
    chats = st.session_state.setdefault("chats", {})
    history = _clean(chats.get(trip_id, []))
    chats[trip_id] = history

    if history and st.button("🧹 Clear chat", key="chat_clear"):
        chats[trip_id] = []
        st.rerun()

    quick = None
    intro = st.empty()
    if not history:
        with intro.container():
            ui.empty("forum", "Ask me anything about this trip",
                     "Claude can see all confirmed bookings. Type below, or tap a question.")
            cols = st.columns(len(QUICK_QUESTIONS))
            for i, (col, (label, prompt)) in enumerate(zip(cols, QUICK_QUESTIONS)):
                if col.button(label, key=f"chat_quick_{i}", use_container_width=True):
                    quick = prompt

    for m in history:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    question = st.chat_input("Ask Claude about this trip…") or quick
    if not question:
        return
    intro.empty()
    history.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    meter = []
    with st.chat_message("assistant"):
        reply = _answer(trip, rows, history, meter)
        if reply.strip():
            history.append({"role": "assistant", "content": reply})
        else:
            history.pop()                 # don't keep a question without an answer
            st.warning("Claude didn't send an answer. Please try again, or ask a shorter question.")
        if meter:
            st.caption("💰 " + core.meter_summary(meter))
