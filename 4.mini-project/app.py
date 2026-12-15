import json, os
from pathlib import Path
import altair as alt
import streamlit as st
from dotenv import load_dotenv
from groq import Groq
import core

load_dotenv()
st.set_page_config(page_title="Incident Summarizer", layout="wide")
st.title("Server Log Incident Summarizer")

def api_key():
    try:
        return st.secrets["GROQ_API_KEY"]
    except Exception:
        return os.getenv("GROQ_API_KEY")

model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
version = st.sidebar.selectbox("Prompt version", ["v2", "v1"])
min_errors = st.sidebar.slider("Minimum errors for a spike", 2, 30, 5)

file = st.file_uploader("Upload server_logs.csv", type="csv")
if not file:
    st.stop()
try:
    df = core.load(file)
except ValueError as e:
    st.error(str(e))
    st.stop()

st.caption(f"{len(df)} valid rows (preview is local and unmasked)")
st.dataframe(df.head(100))
if not df["level"].eq("ERROR").any():
    st.success("No ERROR entries found. Nothing to report and no API call made.")
    st.stop()

t = core.timeline(df, min_errors)
base = alt.Chart(t).encode(x="window:T", y="errors:Q")
marks = base.transform_filter("datum.spike").mark_point(color="red", size=120, filled=True)
st.subheader("Error timeline (red dots = spikes)")
st.altair_chart(base.mark_line().encode(color="service:N") + marks, use_container_width=True)

found = core.incidents(t)
if not found:
    st.info("Errors exist, but no spikes at this threshold. Lower it in the sidebar.")
    st.stop()
inc = st.selectbox("Incident", found, format_func=lambda i: f"{i['service']} | {i['start']} | peak {int(i['peak'])}")
errors, f = core.facts(df, inc)
lines, masked = core.group_errors(errors)
st.metric("Values masked in this incident", masked)
with st.expander("Exactly what is sent to the AI"):
    payload = json.dumps({"facts": f, "error_groups": lines}, indent=1)
    st.code(payload, language="json")

key = f"{file.file_id}|{inc['service']}|{inc['start']}|{min_errors}|{version}"
if st.button("Generate incident report", type="primary"):
    st.session_state.pop(key, None)
    if not api_key():
        st.error("GROQ_API_KEY is not set in st.secrets or .env.")
    else:
        try:
            prompt = (Path(__file__).parent / "prompts" / f"{version}.txt").read_text()
            with st.spinner("Writing report..."):
                r = Groq(api_key=api_key(), timeout=60).chat.completions.create(
                    model=model, temperature=0.2, max_completion_tokens=3000,
                    response_format={"type": "json_object"},
                    messages=[{"role": "system", "content": prompt},
                              {"role": "user", "content": payload}])
            ai = core.parse_ai(r.choices[0].message.content)
            st.session_state[key] = core.report(f, lines, ai)
        except ValueError as e:
            st.error(str(e))
        except Exception as e:
            st.error(f"Groq API error ({type(e).__name__}). Check the key, model and rate limit, then retry.")

if key in st.session_state:
    st.markdown(st.session_state[key])
    st.download_button("Download report", st.session_state[key], "incident_report.md")
