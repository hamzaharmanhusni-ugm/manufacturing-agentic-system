"""Prompt channel: a person asks in natural language; Claude decides which agents to ask, the agents compute, Claude answers.
Chat sessions like a chat app: new chat, switch, delete. Sessions are kept per role in data/stores/chat_sessions.json."""
import json
import time
import uuid
from pathlib import Path

import streamlit as st

import ui
from client import post, role
from i18n import T, lang

STORE = Path(__file__).resolve().parents[2] / "data" / "stores" / "chat_sessions.json"
EXAMPLES = {
    "English": ["Which silo is most critical and which ship can reach it, how far?", "Which ships are at risk of breaking down this week?",
                "When should a ship leave for PP F, given the waves?", "How much cement is in the factory main silos?"],
    "Bahasa Indonesia": ["Silo mana yang paling kritis dan kapal mana yang bisa mencapainya, berapa jauh?", "Kapal mana yang berisiko rusak minggu ini?",
                         "Kapan kapal sebaiknya berangkat ke PP F, melihat tinggi ombak?", "Berapa stok semen di silo utama pabrik?"],
}

st.markdown("""<style>
.chat-empty {text-align:center; padding:64px 12px 22px;}
.chat-empty h3 {margin:0 0 6px; font-family:Fraunces, Georgia, serif; font-weight:600; font-size:1.5rem; letter-spacing:-0.01em; color:#0f1b2d;}
.chat-empty p {color:#5b6b80; margin:0; font-size:.9rem;}
.sess-h {font-size:.8rem; font-weight:600; color:#5b6b80; margin:14px 0 6px;}
.sess-none {font-size:.82rem; color:#64748b; padding:6px 2px;}
/* session list: quiet rows, left-aligned text */
[class*="st-key-open-"] .stButton button {color:#334155; padding:4px 8px;}
[class*="st-key-open-"] .stButton button:hover {background:#f1f5f9; color:#0f766e;}
[class*="st-key-open-"] .stButton button > div {justify-content:flex-start; width:100%;}
[class*="st-key-open-"] .stButton button p {white-space:nowrap; overflow:hidden; text-overflow:ellipsis; text-align:left;}
[class*="st-key-del-"] .stButton button {color:#94a3b8; padding:4px;}
[class*="st-key-del-"] .stButton button:hover {color:#dc2626;}
/* example questions: quiet suggestion chips */
[class*="st-key-ex-"] .stButton button {background:#f8fafc !important; border:1px solid #e2e8f0 !important; color:#334155 !important;
  border-radius:12px !important; font-weight:400; box-shadow:none; padding:8px 16px; min-height:0;}
[class*="st-key-ex-"] .stButton button > div, [class*="st-key-ex-"] .stButton button > div > span {justify-content:flex-start; width:100%; text-align:left;}
[class*="st-key-ex-"] .stButton button p {text-align:left; font-size:.88rem; white-space:normal; overflow:visible;}
[class*="st-key-ex-"] .stButton button:hover {border-color:#0f766e !important; color:#0f766e !important; background:#f0fdfa !important;}
[class*="st-key-ex-"] [data-testid="stIconMaterial"] {color:#0f766e;}
/* chat avatars: teal agent, neutral user */
[data-testid="stChatMessage"]:has([aria-label="Chat message from assistant"]) [data-testid^="stChatMessageAvatar"] {background:#0f766e !important; border-radius:8px;}
[data-testid="stChatMessage"]:has([aria-label="Chat message from assistant"]) [data-testid^="stChatMessageAvatar"] span {color:#fff !important;}
[data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) [data-testid^="stChatMessageAvatar"] {background:#e2e8f0 !important; border-radius:8px;}
[data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) [data-testid^="stChatMessageAvatar"] span {color:#475569 !important;}
</style>""", unsafe_allow_html=True)
NEW = "__new__"  # "New chat" pressed: keep the empty canvas across reruns instead of falling back to the latest session
AVATAR = {"assistant": ":material/support_agent:", "user": ":material/person:"}


def load():
    try:
        return json.loads(STORE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(all_):
    STORE.parent.mkdir(parents=True, exist_ok=True)
    STORE.write_text(json.dumps(all_, ensure_ascii=False, indent=1), encoding="utf-8")


ui.header("Ask the agents", "Ask in your own words. Claude calls the enterprise agents as tools and answers only with their numbers.", synthetic=True)

all_sessions = load()
mine = all_sessions.setdefault(role(), {})
cur = st.session_state.get("chat_id")
if cur == NEW:
    cur = None
elif cur not in mine:
    cur = max(mine, key=lambda k: mine[k]["updated"]) if mine else None

side, main = st.columns([1, 3.4], gap="large")
with side:
    with st.container(border=True, height=626):  # same height as the chat box plus its input, so both columns end together
        if st.button(T("New chat"), icon=":material/add_comment:", use_container_width=True, type="primary"):
            cur = None  # empty canvas; the session is created on the first question
        st.markdown(f'<div class="sess-h">{T("Chat sessions")}</div>', unsafe_allow_html=True)
        if not mine:
            st.markdown(f'<div class="sess-none">{T("No chats yet. Your questions are saved here.")}</div>', unsafe_allow_html=True)
        for sid in sorted(mine, key=lambda k: -mine[k]["updated"]):
            c1, c2 = st.columns([6, 1], vertical_alignment="center", gap="small")
            t = mine[sid]["title"]
            label = t[:34] + ("…" if len(t) > 34 else "")
            if c1.button(label, key=f"open-{sid}", use_container_width=True, icon=":material/chat_bubble:", type="tertiary"):
                cur = sid
            if c2.button("", key=f"del-{sid}", icon=":material/delete:", help=T("Delete this chat"), type="tertiary"):
                mine.pop(sid)
                save(all_sessions)
                st.session_state.pop("chat_id", None)
                st.rerun()
st.session_state["chat_id"] = cur or NEW
if cur:  # the open session: subtle teal tint, not a second solid button
    st.markdown(f'<style>.st-key-open-{cur} .stButton button {{background:#f0fdfa; color:#0f766e; font-weight:600;}}</style>', unsafe_allow_html=True)

with main:
    sess = mine.get(cur) if cur else None
    box = st.container(height=560, border=True)
    with box:
        if not sess or not sess["messages"]:
            st.markdown(f'<div class="chat-empty"><h3>{T("What do you want to know?")}</h3>'
                        f'<p>{T("Pick an example or type your own question below.")}</p></div>', unsafe_allow_html=True)
            g = st.columns(2)
            for i, ex in enumerate(EXAMPLES.get(lang(), EXAMPLES["English"])):
                if g[i % 2].button(ex, key=f"ex-{i}", use_container_width=True, icon=":material/lightbulb:"):
                    st.session_state["pending_q"] = ex
                    st.rerun()
        for h in (sess or {}).get("messages", []):
            with st.chat_message(h["role"], avatar=AVATAR.get(h["role"])):
                st.markdown(h["text"])
                if h.get("trace"):
                    with st.expander(f"{T('Agents consulted')} ({len(h['trace'])}) · {h['source']}"):
                        for t in h["trace"]:
                            st.markdown(f"{ui.agent_icon(t['agent'], 26)}{ui.chip(t['enterprise'] if t['enterprise'] != 'global' else 'global')} "
                                        f"**{ui.e(t['agent'])}**: {ui.e(t['request'])}", unsafe_allow_html=True)
    typed = st.chat_input(T("Ask the agents about silos, ships, weather, maintenance or the dispatch plan"))

q = typed or st.session_state.pop("pending_q", None)
if q:
    if not cur or cur not in mine:
        cur = uuid.uuid4().hex[:8]
        mine[cur] = {"title": q, "updated": time.time(), "messages": []}
    sess = mine[cur]
    if not sess["messages"]:
        sess["title"] = q
    history = [{"role": m["role"], "content": m["text"]} for m in sess["messages"]]
    sess["messages"].append({"role": "user", "text": q})
    with box:
        with st.chat_message("user", avatar=AVATAR["user"]):
            st.markdown(q)
        with st.chat_message("assistant", avatar=AVATAR["assistant"]):
            with st.spinner(T("The agents are working...")):
                try:
                    ans = post("orchestrator", "/ask", {"question": q, "role": role(), "history": history})
                except RuntimeError as ex:
                    ans = {"answer": f"{T('Request failed')}: {ex}", "source": "error", "trace": []}
    sess["messages"].append({"role": "assistant", "text": ans["answer"], "trace": ans.get("trace", []), "source": ans.get("source", "")})
    sess["updated"] = time.time()
    save(all_sessions)
    st.session_state["chat_id"] = cur
    st.rerun()
