import os
import requests
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")

st.set_page_config(
    page_title="Spotify Architecture RAG",
    page_icon="🎵",
    layout="wide",
)

st.title("🎵 Spotify Web App Architecture — RAG Q&A")
st.caption("Ask questions strictly grounded in `spotify_web_app_architecture.pdf`.")


def check_health():
    try:
        res = requests.get(f"{BACKEND_URL}/health", timeout=5)
        if res.status_code == 200:
            return res.json()
    except Exception:
        return None
    return None


# Sidebar: Status, Ingestion, and Settings
with st.sidebar:
    st.header("Controls")

    health = check_health()
    if health and health.get("status") == "ok":
        st.success("Backend: Connected")
        if health.get("index_ready"):
            st.info("Vector Index: Ready")
        else:
            st.warning("Vector Index: Not built yet")
    else:
        st.error("Backend: Unreachable")

    if st.button("Index / Re-index PDF", use_container_width=True):
        with st.spinner("Indexing spotify_web_app_architecture.pdf..."):
            try:
                res = requests.post(f"{BACKEND_URL}/ingest", timeout=120)
                if res.status_code == 200:
                    data = res.json()
                    st.success(
                        f"Indexed {data['pages_loaded']} pages into {data['chunks_created']} chunks."
                    )
                    st.rerun()
                else:
                    st.error(f"Error: {res.text}")
            except Exception as e:
                st.error(f"Request failed: {e}")

    st.divider()
    top_k = st.slider("Retrieved chunks (top_k)", min_value=1, max_value=8, value=4)

    if st.button("Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.rerun()


# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display existing chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("sources"):
            with st.expander("View Source Context"):
                for idx, src in enumerate(message["sources"], start=1):
                    page = src.get("page")
                    header = f"**Chunk {idx}**" + (f" (Page {page})" if page else "")
                    st.markdown(header)
                    st.code(src["content"], language="text")

# Chat input
if prompt := st.chat_input("Ask about the microservices, databases, frontend routes..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Searching architecture document..."):
            try:
                res = requests.post(
                    f"{BACKEND_URL}/query",
                    json={"question": prompt, "top_k": top_k},
                    timeout=60,
                )
                if res.status_code == 200:
                    data = res.json()
                    answer = data["answer"]
                    sources = data.get("sources", [])
                    st.markdown(answer)
                    if sources:
                        with st.expander("View Source Context"):
                            for idx, src in enumerate(sources, start=1):
                                page = src.get("page")
                                header = f"**Chunk {idx}**" + (f" (Page {page})" if page else "")
                                st.markdown(header)
                                st.code(src["content"], language="text")
                    st.session_state.messages.append(
                        {"role": "assistant", "content": answer, "sources": sources}
                    )
                else:
                    error_msg = f"Backend error ({res.status_code}): {res.text}"
                    st.error(error_msg)
            except Exception as e:
                st.error(f"Could not reach backend: {e}")
