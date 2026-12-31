"""Run with python -m streamlit run app.py --server.address 127.0.0.1"""

from contextlib import closing
from uuid import uuid4

import streamlit as st
from dotenv import load_dotenv

from synapse_graph.assistant import CloudError, enabled, score_label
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
available = enabled()
cloud = st.sidebar.checkbox("Use Llama 3 (Ollama)", disabled=not available) and available
st.sidebar.caption(
    "Llama 3 checks skills in new uploads and role descriptions and answers questions on this computer."
    if available else "Start Ollama with llama3 installed and refresh. Keyword matching still works."
)
st.sidebar.caption("New batches leave prior profiles in storage.")


def add_examples(service):
    for label, content in [("River", b"Python Docker"), ("Sky", b"Figma"),
                           ("Forest", b"Python Docker Kubernetes Figma")]:
        service.upload(state.batch, label + ".txt", content)
    state["job_" + state.batch] = "Python Docker Kubernetes Figma"


def show_roles(service, profile):
    for match in service.roles(state.batch, profile["id"]):
        st.text(f"{match['title']} · {match['score']:.1%} coverage")
    st.caption("These broad O*NET skill lists cover many tools. Scores describe overlap only.")


def render(service):
    reference = service.reference is not None and st.sidebar.checkbox("Reference benchmark scoring")
    if reference:
        st.sidebar.caption("Related skills can outscore exact matches. Weighted scores can exceed 1.")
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
        if state.get("source") != (job, cloud, reference):
            state.required = []
            state.reply = ""
        if st.button("Rank profiles", disabled=not people or not job.strip(), type="primary"):
            state.source = (job, cloud, reference)
            state.required = service.job(state.batch, job, cloud)
            if not state.required:
                st.warning("No catalog skills found. Include the tools needed for this role.")
    with results:
        st.subheader("Ranked profiles")
        if not state.required:
            st.info("Add a batch and describe the role to see skill matches.")
            return
        demand = state.required
        if reference:
            with st.expander("Requirement weights"):
                demand = {skill: st.selectbox(skill, [0.5, 1., 1.5], index=1,
                          key=f"weight-{state.batch}-{skill}") for skill in state.required}
            if demand != state.get("weights"):
                state.reply = ""
                state.weights = demand
        rows = service.ranking(state.batch, demand, reference)
        for i, row in enumerate(rows, 1):
            label = score_label(row) if reference else f"{row['score']:.1%} coverage"
            with st.expander(f"#{i} · {label}"):
                st.text(row["name"])
                for item in row["details"]:
                    support = " → ".join(item["path"]) if item["status"] == "related" else item["skill"]
                    credit = f"{item['credit']:.3f} pts" if reference else f"{item['credit']:.0%}"
                    st.text(f"{item['status']} · {credit} · {support}")
        with st.form("question"):
            question = st.text_input("Ask about ranks", placeholder="Explain #1 and #2", max_chars=700)
            if st.form_submit_button("Ask"):
                state.reply = service.ask(state.batch, demand, question, cloud, reference)
        if state.reply:
            st.text(state.reply)


with closing(Service()) as backend:
    try:
        render(backend)
    except (ValueError, CloudError) as exc:
        st.error(str(exc))
