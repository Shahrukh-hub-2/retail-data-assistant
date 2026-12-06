import os

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")
API_KEY = os.getenv("API_KEY", "dev-secret-123")
HEADERS = {"X-API-Key": API_KEY}


def to_table(columns, rows):
    header = "| " + " | ".join(columns) + " |"
    line = "|" + "---|" * len(columns)
    body = "\n".join("| " + " | ".join(str(v) for v in row) + " |" for row in rows)
    return f"{header}\n{line}\n{body}"


st.set_page_config(page_title="Desert Mart Assistant", page_icon="🛒")
st.title("🛒 Desert Mart Assistant")
st.caption("Ask about store policies or sales data. Sales queries need your approval before they run.")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_sql" not in st.session_state:
    st.session_state.pending_sql = None

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

question = st.chat_input("Type your question...")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    try:
        r = requests.post(f"{API_URL}/ask", json={"question": question}, headers=HEADERS, timeout=120)
        r.raise_for_status()
        data = r.json()
    except requests.RequestException as e:
        data = {"type": "error", "answer": f"Could not reach the API: {e}"}

    if data["type"] == "policy":
        reply = data["answer"] + "\n\n*Sources: " + ", ".join(data["sources"]) + "*"
        if data.get("cached"):
            reply += "  ⚡ cached"
    elif data["type"] == "sql_approval":
        st.session_state.pending_sql = data["sql"]
        reply = "I wrote this SQL. Please check it before I run it:\n\n```sql\n" + data["sql"] + "\n```"
    else:
        reply = data.get("answer") or "Something went wrong."

    st.session_state.messages.append({"role": "assistant", "content": reply})
    st.rerun()

if st.session_state.pending_sql:
    col1, col2 = st.columns(2)
    if col1.button("✅ Approve and run"):
        try:
            r = requests.post(
                f"{API_URL}/run-sql",
                json={"sql": st.session_state.pending_sql, "approved": True},
                headers=HEADERS,
                timeout=60,
            )
            if r.ok:
                result = r.json()
                reply = to_table(result["columns"], result["rows"])
            else:
                reply = "Error: " + r.json().get("detail", "SQL could not run.")
        except requests.RequestException as e:
            reply = f"Could not reach the API: {e}"
        st.session_state.messages.append({"role": "assistant", "content": reply})
        st.session_state.pending_sql = None
        st.rerun()
    if col2.button("❌ Cancel"):
        st.session_state.messages.append({"role": "assistant", "content": "Cancelled. Nothing was run."})
        st.session_state.pending_sql = None
        st.rerun()