"""Run with python -m streamlit run app.py --server.address 127.0.0.1"""

from contextlib import closing
from uuid import uuid4

import streamlit as st
from dotenv import load_dotenv

from synapse_graph.assistant import CloudError, enabled
from synapse_graph.scoring import score
from synapse_graph.service import Service

load_dotenv(".env")
st.set_page_config(page_title="Synapse Graph", layout="wide")
st.title("Synapse Graph")
st.caption("Review skill coverage and gaps. Always verify results with the source document.")

state = st.session_state
if st.sidebar.button("New batch") or "batch" not in state:
    state.batch = str(uuid4())
    state.required = []
    state.reply = ""
cloud = st.sidebar.checkbox("Use GPT-5 mini", disabled=not enabled())
st.sidebar.caption(
    "When checked, new document text, job descriptions and questions with scores go to OpenAI. "
    "Only submit material you have permission to share."
    if enabled() else "Local keyword extraction and score summaries are active."
)
st.sidebar.caption("New batches leave prior profiles in storage.")


def add_examples(service):
    for label, content in [("River", b"Python Docker"), ("Sky", b"Figma"),
                           ("Forest", b"Python Docker Kubernetes Figma")]:
        service.upload(state.batch, label + ".txt", content)
    state["job_" + state.batch] = "Python Docker Kubernetes Figma"


def show_roles(service, profile):
    roles = []
    for role in service.data["roles"].values():
        if role["skills"]:
            result = score(service.network, role["skills"], profile["skills"])
            roles.append((result["score"], role["name"]))
    for value, name in sorted(roles, reverse=True)[:5]:
        st.text(f"{name} · {value:.1%} coverage")
    st.caption("These broad O*NET skill lists cover many tools. Scores describe overlap only.")


def render(service):
    panel, results = st.columns([2, 3], gap="large")
    with panel:
        st.subheader("Candidate profiles")
        if st.button("Load fictional profiles"):
            add_examples(service)
            state.required = []
        files = st.file_uploader("Upload résumés", ["pdf", "docx", "txt", "md"],
                                 accept_multiple_files=True, key=state.batch)
        if st.button("Read files", disabled=not files):
            state.reply = ""
            for f in files:
                try:
                    service.upload(state.batch, f.name, f.getvalue(), cloud)
                except (ValueError, CloudError) as error:
                    st.warning(str(error))
        people = service.store.profiles(state.batch)
        if people:
            selected = st.selectbox("Inspect a profile", range(len(people)),
                                    format_func=lambda n: people[n]["name"])
            st.text(", ".join(people[selected]["skills"]))
            with st.expander("Find related roles"):
                show_roles(service, people[selected])
        job = st.text_area("Job description", max_chars=20000, key="job_" + state.batch)
        if state.get("source") != (job, cloud):
            state.required = []
            state.reply = ""
        if st.button("Rank profiles", disabled=not people or not job.strip(), type="primary"):
            state.source = (job, cloud)
            state.required = service.job(state.batch, job, cloud)
            if not state.required:
                st.warning("No catalog skills found. Include the tools needed for this role.")
    with results:
        st.subheader("Ranked profiles")
        if not state.required:
            st.info("Add a batch and describe the role to see skill matches.")
            return
        rows = service.ranking(state.batch, state.required)
        for i, row in enumerate(rows, 1):
            with st.expander(f"#{i} · {row['score']:.1%} coverage"):
                st.text(row["name"])
                for item in row["details"]:
                    support = " → ".join(item["path"]) if item["status"] == "related" else item["skill"]
                    st.text(f"{item['status']} · {item['credit']:.0%} · {support}")
        with st.form("question"):
            question = st.text_input("Ask about ranks", placeholder="Explain #1 and #2", max_chars=700)
            if st.form_submit_button("Ask"):
                state.reply = service.ask(state.batch, state.required, question, cloud)
        if state.reply:
            st.text(state.reply)


with closing(Service()) as backend:
    try:
        render(backend)
    except (ValueError, CloudError) as exc:
        st.error(str(exc))
