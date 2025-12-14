# ==========
# IMPORTS 
# ==========
import streamlit as st
import os
import sys

# ==========
# Path setup
# ==========
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.append(BASE_DIR)

# ------------ DB + Modules ------------
from app.data.db import connect_database, load_all_csv_data
from app.data.schema import create_all_tables

# Utility functions
from utils import view_records, add_new_record, update_delete_record

# ------------------- DATABASE -------------------
DATA_DIR = os.path.join(BASE_DIR, "DATA")
DB_FILE = os.path.join(DATA_DIR, "intelligence_platform.db")

conn = connect_database(DB_FILE)
create_all_tables(conn)

load_all_csv_data(conn, os.path.join(DATA_DIR, "cyber_incidents.csv"), "cyber_incidents")
load_all_csv_data(conn, os.path.join(DATA_DIR, "it_tickets.csv"), "it_tickets")
load_all_csv_data(conn, os.path.join(DATA_DIR, "datasets_metadata.csv"), "datasets_metadata")
# df.to_sql( 'cyber_incidents', conn, if_exists='append', index=False ) 

# ------------------- LOGIN CHECK -------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# Guard login
if not st.session_state.logged_in:
    st.error("You must be logged in.")
    if st.button("Go to Login"):
        st.switch_page("Home.py")
    st.stop()

# ------------------- UI HEADER -------------------
st.set_page_config(page_title="Wave - Dashboard", layout="wide", page_icon="assets/logo.png")
st.image("assets/banner2.png", caption = "banner image", use_container_width=True)

# ------------------- SIDEBAR -------------------
domain = st.sidebar.selectbox("Select Domain", ["Cybersecurity", "IT Operations", "Data Science"])
options = st.sidebar.multiselect(
    "Select Actions", ["📄 View Records", "➕ Add New Record", "✏ Update / Delete"], default="📄 View Records"
    )

# ------------------- ACTIONS -------------------
domain_options = {
    "Cybersecurity": "cyber_incidents",
    "IT Operations": "it_tickets",
    "Data Science": "datasets_metadata"
}

table_name = domain_options[domain]

if "📄 View Records" in options:
    view_records(conn, table_name)
if "➕ Add New Record" in options:
    add_new_record(conn, table_name)
if "✏ Update / Delete" in options:
    update_delete_record(conn, table_name)
    st.stop()

# ------------------- LOGOUT -------------------
st.divider()
if st.button("Log Out"):
    st.session_state.logged_in = False
    st.success("Logged out!")
    st.switch_page("Home.py")

