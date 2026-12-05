"""Main Moon restaurant voice agent — Streamlit web demo.

Same ordering brain as agent.py (real Main Moon menu, 216 items).
Here the visitor types as the caller; on the phone version the same
reply strings will feed text-to-speech.

Run locally:  streamlit run app.py
Deploy:       push this folder to GitHub, then New app on Streamlit Cloud
              with main file app.py. No keys, no secrets needed.
"""
import streamlit as st

from agent import Agent, load_menu


def fresh_agent():
    return Agent(load_menu())


st.set_page_config(page_title="Main Moon — Voice Agent", page_icon="🥡")

if "agent" not in st.session_state:
    st.session_state.agent = fresh_agent()
if "messages" not in st.session_state:
    st.session_state.messages = []
    greeting = st.session_state.agent.greeting()
    st.session_state.messages.append({"role": "agent", "text": greeting})

agent = st.session_state.agent
menu = agent.menu
rest = menu["restaurant"]

st.title("🥡 Main Moon — Voice Agent")
st.caption(f"{rest['name']} · {rest['address']} · {rest['phone']}")
st.caption("Type as a caller — try “What soups do you have?”")

# --- sidebar: live order + restaurant details -------------------------
with st.sidebar:
    st.header("Your order")
    if agent.order:
        for item in agent.order:
            desc = item["item"]
            if item.get("size"):
                desc += f" ({item['size']})"
            st.text(f"- {desc}: ${item['price']:.2f}")
        st.text(f"Total: ${agent.total():.2f}")
    else:
        st.write("Nothing ordered yet.")
    st.divider()
    st.write(f"📞 {rest['phone']}")
    st.write(f"📍 {rest['address']}")
    if st.button("Start a new order"):
        st.session_state.agent = fresh_agent()
        st.session_state.messages = [
            {"role": "agent", "text": st.session_state.agent.greeting()}
        ]
        st.rerun()

# --- chat history ------------------------------------------------------
# st.text (not st.write): agent replies contain $ prices, and st.write
# renders $...$ as LaTeX, which showed prices as green code-like spans.
for msg in st.session_state.messages:
    with st.chat_message("assistant" if msg["role"] == "agent" else "user"):
        st.text(msg["text"])

# --- new caller message -------------------------------------------------
if prompt := st.chat_input("Type what the caller says…"):
    st.session_state.messages.append({"role": "caller", "text": prompt})
    with st.chat_message("user"):
        st.text(prompt)
    reply = agent.reply(prompt)
    st.session_state.messages.append({"role": "agent", "text": reply})
    with st.chat_message("assistant"):
        st.text(reply)
    st.rerun()
