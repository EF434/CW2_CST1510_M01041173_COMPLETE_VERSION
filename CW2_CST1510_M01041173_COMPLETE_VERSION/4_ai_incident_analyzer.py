# ------------------- IMPORTS -------------------
import os
import sys
import streamlit as st
from openai import OpenAI, APIConnectionError, APIStatusError, RateLimitError

# ------------------- PATH SETUP -------------------
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.append(BASE_DIR)

# ------------------- MODULES -------------------
from app.data.db import connect_database
from app.data.schema import create_all_tables
from app.data.incidents import get_all_incidents
from app.data.tickets import get_all_tickets
from app.data.datasets import get_all_datasets
from utils import get_assistant_prompt

# ------------------- OPENAI CLIENT -------------------
client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])

# ------------------- PAGE CONFIG -------------------
st.set_page_config(page_title="Wave - AI Analyzer", layout="wide", page_icon="assets/logo.png")
st.image("assets/banner4.png", caption="banner image", use_container_width=True)

# ------------------- LOGIN CHECK -------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.error("You must be logged in.")
    if st.button("Go to Login"):
        st.switch_page("Home.py")
    st.stop()

# Get username from session
username = st.session_state.get("username", "Unknown User")

# ------------------- DATABASE -------------------
DATA_DIR = os.path.join(BASE_DIR, "DATA")
DB_FILE = os.path.join(DATA_DIR, "intelligence_platform.db")
conn = connect_database(DB_FILE)
create_all_tables(conn)

# ------------------- LOAD DATA -------------------
incidents = get_all_incidents(conn)
tickets = get_all_tickets(conn)
datasets = get_all_datasets(conn)

# ------------------- DOMAIN SELECTION -------------------
domain = st.selectbox("Select Domain", ["Cybersecurity", "IT Operations", "Data Science"])
assistant_prompt = get_assistant_prompt(domain)

# ------------------- CUSTOM AVATARS -------------------
USER_ICON = "assets/user.png"
ASSISTANT_ICON = "assets/chatbot.png"

# ------------------- DOMAIN HEADER -------------------
st.markdown(
    f"""
    <div style='font-weight:bold; font-size:28px; text-align:center;
    color:#0b3d91; border-bottom:3px solid #ff4b4b; margin-top:20px;'>{domain} Analyzer
    </div>
    """,
    unsafe_allow_html=True
)
st.caption("Powered by GPT-4o")

# ------------------- AI ANALYSIS -------------------
def analyze_and_stream(domain_name, incident=None, ticket=None, dataset=None):
    """Generates AI analysis for the selected item using assistant_prompt."""
    
    # --- Construct prompt dynamically ---
    if domain_name == "Cybersecurity":
        prompt_text = f"""Analyze this cybersecurity incident:
Type: {incident['incident_type']}
Severity: {incident['severity']}
Description: {incident['description']}
Status: {incident['status']}

When analyzing an incident, ALWAYS provide:
1. Root cause analysis
2. Immediate actions needed
3. Long-term prevention measures
4. Risk assessment (impact + likelihood)

Tone: Professional, concise, technically accurate
Format: Bullet points, clear subheadings
"""
    elif domain_name == "IT Operations":
        prompt_text = f"""Analyze this IT ticket:
Ticket ID: {ticket['ticket_id']}
Priority: {ticket['priority']}
Status: {ticket['status']}
Category: {ticket['category']}
Subject: {ticket['subject']}
Description: {ticket['description']}

When analyzing a ticket, ALWAYS provide:
1. Root cause analysis
2. Immediate actions / troubleshooting steps
3. Long-term stability & optimization measures
4. Impact assessment on users/systems

Tone: Practical, solution-focused
Format: Clear steps and recommendations
"""
    else:
        prompt_text = f"""Analyze this dataset:
Name: {dataset['dataset_name']}
Category: {dataset['category']}
Source: {dataset['source']}
Last Updated: {dataset['last_updated']}
Record Count: {dataset['record_count']}
File Size (MB): {dataset['file_size_mb']}

When analyzing a dataset, ALWAYS provide:
1. Data quality assessment (missing values, outliers, schema issues)
2. Insights & patterns discovered
3. Recommended visualizations
4. Potential ML/statistical techniques that apply

Tone: Educational, analytical, clear
Format: Bullet points and explanations when needed
"""

    # --- Setup placeholders for missing session variables ---
    model = "gpt-4o"  # Replace with your model
    temperature = 0.7  # Adjust if needed
    user_key = "user1"  # Replace with your chat history key
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = {user_key: [{"role": "user", "content": prompt_text}]}

    try:
        completion = client.chat.completions.create(
            model=model,
            messages=st.session_state.chat_history[user_key],
            temperature=temperature,
            stream=True
        )

        with st.chat_message("assistant", avatar=ASSISTANT_ICON):
            container = st.empty()
            full_reply = ""
            cursor_states = ["▌", " ", ""]
            index = 0

            for chunk in completion:
                delta = chunk.choices[0].delta
                if delta.content:
                    full_reply += delta.content
                    container.markdown(full_reply + cursor_states[index % len(cursor_states)])
                    index += 1

            container.markdown(full_reply)

    except APIConnectionError:
        st.error("Failed to connect to OpenAI API.")
    except RateLimitError:
        st.error("Rate limit exceeded. Try again later.")
    except APIStatusError as e:
        st.error(f"OpenAI API returned an error: {e.status_code}")
    except Exception as e:
        st.error(f"An unexpected error occurred: {e}")

# ------------------- CYBERSECURITY INCIDENTS -------------------
selected_item = None

if domain == "Cybersecurity" and not incidents.empty:
    incident_list = incidents.to_dict(orient="records")
    selected_idx = st.selectbox(
        "Select incident to analyze:",
        range(len(incident_list)),
        format_func=lambda i: f"{incident_list[i]['id']}: {incident_list[i]['incident_type']} - {incident_list[i]['severity']}",
        key="incident_select"
    )
    selected_item = incident_list[selected_idx]
    st.subheader("📋 Incident Details")
    st.write(selected_item)
    if st.button("🤖 Analyze Incident", key="analyze_incident"):
        with st.spinner("AI analyzing incident..."):
            analyze_and_stream("Cybersecurity", incident=selected_item)

# ------------------- IT OPERATIONS TICKETS -------------------
elif domain == "IT Operations" and not tickets.empty:
    ticket_list = tickets.to_dict(orient="records")
    selected_idx = st.selectbox(
        "Select ticket to analyze:",
        range(len(ticket_list)),
        format_func=lambda i: f"{ticket_list[i]['ticket_id']}: {ticket_list[i]['subject']} - {ticket_list[i]['priority']}",
        key="ticket_select"
    )
    selected_item = ticket_list[selected_idx]
    st.subheader("📋 Ticket Details")
    st.write(selected_item)
    if st.button("🤖 Analyze Ticket", key="analyze_ticket"):
        with st.spinner("AI analyzing ticket..."):
            analyze_and_stream("IT Operations", ticket=selected_item)

# ------------------- DATA SCIENCE DATASETS -------------------
elif domain == "Data Science" and not datasets.empty:
    dataset_list = datasets.to_dict(orient="records")
    selected_idx = st.selectbox(
        "Select dataset to analyze:",
        range(len(dataset_list)),
        format_func=lambda i: f"{dataset_list[i]['dataset_name']} - {dataset_list[i]['category']}",
        key="dataset_select"
    )
    selected_item = dataset_list[selected_idx]
    st.subheader("📋 Dataset Details")
    st.write(selected_item)
    if st.button("🤖 Analyze Dataset", key="analyze_dataset"):
        with st.spinner("AI analyzing dataset..."):
            analyze_and_stream("Data Science", dataset=selected_item)

# ------------------- LOGOUT -------------------
st.divider()
if st.button("Log Out"):
    st.session_state.logged_in = False
    st.success("Logged out!")
    st.switch_page("Home.py")
