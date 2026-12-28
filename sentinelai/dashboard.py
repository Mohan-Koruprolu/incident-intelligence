"""Optional local Streamlit dashboard with explicit human confirmation."""
import json
import streamlit as st
from engine import RULES, fixture, investigate, confirm

st.set_page_config(page_title="SentinelAI | Incident intelligence",page_icon="🛡️",layout="wide")
st.title("SentinelAI")
st.caption("Evidence-driven incident investigations · synthetic telemetry lab")
scenario=st.sidebar.selectbox("Fault scenario",["healthy",*RULES])
mode=st.sidebar.radio("Evidence source",["Synthetic","Custom JSON"])
event=fixture(None if scenario=="healthy" else scenario)
raw=st.text_area("Telemetry JSON",json.dumps(event,indent=2),height=300)
if st.button("Investigate",type="primary"):
    try:
        if mode=="Custom JSON":
            event=json.loads(raw)
        st.session_state["report"]=investigate(event)
        st.session_state["confirmed"]=False
    except (ValueError,TypeError,KeyError) as exc:
        st.error(str(exc))
if "report" in st.session_state:
    report=st.session_state["report"]
    st.subheader(f'Investigation: {report["service"]}')
    a,b,c=st.columns(3)
    a.metric("Candidates",len(report["candidates"]))
    b.metric("Status",report["status"])
    c.metric("Latency",f'{report["elapsed_ms"]} ms')
    if report["top_cause"]:
        st.info("Leading hypothesis: "+report["top_cause"])
    else:
        st.warning("Abstained: insufficient or conflicting evidence.")
    for candidate in report["candidates"]:
        with st.expander(candidate["cause"],expanded=True):
            st.write("Independent signal count:",candidate["support"])
            st.write("Prior confirmations:",candidate["prior_confirmations"])
            st.dataframe(candidate["evidence"],use_container_width=True)
            st.write("Suggested action:",candidate["suggested_action"])
    st.warning(report["warning"])
    if report["top_cause"]:
        approve=st.checkbox("I independently verified the proposed cause")
        if st.button("Record confirmed cause",disabled=not approve or st.session_state["confirmed"]):
            confirm("memory.sqlite3",report["service"],report["top_cause"])
            st.session_state["confirmed"]=True
            st.success("Recorded as human-confirmed; no action executed.")
    st.download_button("Export incident report",json.dumps(report,indent=2),"incident.json")
