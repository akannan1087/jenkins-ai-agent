import asyncio
import os

import streamlit as st
from agents import Runner, set_tracing_disabled
from agent import agent
from jenkins_tools import Investigation, list_jobs

st.set_page_config(
    page_title="CoachDevOps AI Agent", page_icon="🤖", layout="wide"
)
set_tracing_disabled(True)

st.markdown("""
<style>
  .block-container {
    max-width: 1200px;
    padding-top: 2rem;
    padding-bottom: 2rem;
  }
</style>
<div style="background:#102b50;color:white;border-radius:12px;padding:20px 24px">
<h2 style="color:white;margin:0">CoachDevOps AI Agent</h2>
<p style="margin:5px 0 0;color:#dbeafe">Jenkins troubleshooting · Read-only</p>
</div>
""", unsafe_allow_html=True)

# Load jobs once per session, or when the user clicks Refresh.
required = ["JENKINS_URL", "JENKINS_USER", "JENKINS_API_TOKEN"]
missing = [key for key in required if not os.getenv(key)]
if missing:
    st.error("Missing environment settings: " + ", ".join(missing))
    st.stop()

refresh = st.button("Refresh Jenkins jobs", icon=":material/refresh:")
if refresh or "jobs" not in st.session_state:
    st.session_state.pop("investigation", None)
    st.session_state.pop("report", None)
    try:
        with st.spinner("Loading Jenkins jobs..."):
            st.session_state.jobs = list_jobs()
        st.session_state.pop("job_error", None)
    except (RuntimeError, ValueError, KeyError) as exc:
        st.session_state.jobs = []
        st.session_state.job_error = (str(exc) if isinstance(exc, RuntimeError)
                                      else "Invalid Jenkins URL or job list response.")

if "job_error" in st.session_state:
    st.error(st.session_state.job_error)
    st.info("Check Jenkins connectivity and click Refresh Jenkins jobs.")
    st.stop()

jobs = st.session_state.jobs
st.success(f"Jenkins connected · {len(jobs)} readable job(s)")
if not jobs:
    st.warning("No readable jobs found. Create a lab job or check Job/Read permissions.")
    st.stop()

if st.session_state.get("selected_job") not in jobs:
    st.session_state.pop("selected_job", None)
job = st.selectbox("Select Jenkins job", jobs, index=None,
                   placeholder="Choose a Jenkins job", key="selected_job")
if st.session_state.get("investigation") and st.session_state.investigation.job != job:
    st.session_state.pop("investigation", None)
    st.session_state.pop("report", None)

question = st.text_area("Ask your agent", "Why did my latest build fail?",
                        height=90)
if st.button("Analyze build", type="primary",
             use_container_width=True, disabled=job is None):
    st.session_state.pop("investigation", None)
    st.session_state.pop("report", None)
    if job not in jobs:
        st.warning("Select a Jenkins job from the list.")
    elif not os.getenv("OPENAI_API_KEY"):
        st.error("Configure OPENAI_API_KEY in .env.")
    elif not question.strip():
        st.warning("Enter a question.")
    else:
        context = Investigation(job=job)
        with st.spinner("Investigating Jenkins build..."):
            try:
                result = asyncio.run(Runner.run(
                    agent, question, context=context, max_turns=6
                ))
                st.session_state.report = result.final_output
            except Exception as exc:
                st.error(f"Analysis failed ({type(exc).__name__}). "
                         "Check OpenAI API access, billing and connectivity.")
        st.session_state.investigation = context

if "investigation" in st.session_state:
    context = st.session_state.investigation
    build = context.build
    result = ("RUNNING" if build.get("building") else
              build.get("result") or "Unknown") if build else "Unknown"
    if result not in ("SUCCESS", "FAILURE", "UNSTABLE", "ABORTED", "NOT_BUILT", "RUNNING"):
        result = "Unknown"
    color = {"SUCCESS": "green", "FAILURE": "red",
             "UNSTABLE": "orange", "RUNNING": "blue"}.get(result, "gray")
    st.caption("Investigation results for " + context.job)
    a, b, c = st.columns(3)
    with a.container(border=True):
        st.caption("Jenkins connection")
        st.markdown("### :green[Connected]" if build else "### Not verified")
    with b.container(border=True):
        st.caption("Latest build")
        st.markdown(f"### #{build['number']}" if build else "### —")
    with c.container(border=True):
        st.caption("Build result")
        st.markdown(f"### :{color}[{result}]")

    for error in context.errors:
        st.error(error)
    if result == "FAILURE":
        st.warning("Build failed. Verify the report against Jenkins logs.")
    elif result == "SUCCESS":
        st.success("Build succeeded.")
    elif result == "RUNNING":
        st.info("Build is running. Findings are preliminary.")
    with st.container(border=True):
        st.subheader("Agent activity")
        for name in context.activity:
            st.markdown(":green[✓] " + name)
        if not context.activity:
            st.write("No successful tool calls.")
    if "report" in st.session_state:
        with st.container(border=True):
            st.subheader("Troubleshooting report")
            st.markdown(st.session_state.report)
    if context.logs:
        with st.expander("View retrieved console log tail"):
            st.code(context.logs, language="text")
