"""Dashboard backed by the authenticated API; no direct database access."""
import os
import json
import requests
import streamlit as st
from engine import fixture,RULES
st.set_page_config(page_title="SentinelAI | Platform",layout="wide")
st.title("SentinelAI — Incident Investigation")
st.caption("Authenticated API · LangGraph · PostgreSQL/pgvector")
url=os.getenv("API_URL","http://127.0.0.1:8000")
key=st.sidebar.text_input("API token",value=os.getenv("APP_API_KEY",""),type="password")
scenario=st.selectbox("Synthetic scenario",["healthy",*RULES])
raw=st.text_area("Telemetry JSON",json.dumps(fixture(None if scenario=="healthy" else scenario),indent=2),height=250)
payload=None
try:
    payload=json.loads(raw)
except ValueError:
    st.warning("Enter valid JSON.")
if st.button("Investigate",type="primary",disabled=payload is None):
    try:
        res=requests.post(url+"/v1/investigate",json=payload,headers={"Authorization":"Bearer "+key},timeout=90)
        res.raise_for_status()
        st.session_state["report"]=res.json()
    except (requests.RequestException,ValueError) as exc:
        st.error(str(exc))
if "report" in st.session_state:
    report=st.session_state["report"]
    a,b=st.columns(2)
    a.metric("Elapsed (ms)",report["elapsed_ms"])
    b.metric("Graph steps",len(report["trace"]))
    st.write("Execution trace",report["trace"])
    st.write("Leading hypothesis:",report["top_cause"] or "Abstained")
    for item in report["candidates"]:
        with st.expander(item["cause"]):
            st.dataframe(item["evidence"])
    st.write("Retrieved runbooks",report["guidance"])
    st.warning(report["warning"])
    st.json(report)
