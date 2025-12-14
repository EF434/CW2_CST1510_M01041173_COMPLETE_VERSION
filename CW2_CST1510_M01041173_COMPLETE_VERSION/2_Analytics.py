# ------------------- IMPORTS -------------------
import streamlit as st
import plotly.express as px
import seaborn as sns
import matplotlib.pyplot as plt
import altair as alt
import time
import numpy as np
import pandas as pd
import sys
import os

# Path setup
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.append(BASE_DIR)

# ------------  Modules ------------
from app.data.db import connect_database, load_all_csv_data
from app.data.schema import create_all_tables

# Cybersecurity
from app.data.incidents import (
    get_all_incidents, get_incidents_by_type_count,
    get_high_severity_by_status, get_incident_types_with_many_cases,
    get_incident_trend, unresolved_incidents_by_type,
    get_response_bottleneck
)

# IT Operations 
from app.data.tickets import (
    get_all_tickets, get_ticket_trend,
    get_unresolved_tickets, get_ticket_delays
)

# Data Science
from app.data.datasets import (
    get_all_datasets, list_datasets_by_source,
    get_top_recent_updates, display_resource_usage,
    get_quality_issues
)

# ------------------- STREAMLIT CONFIG -------------------
st.set_page_config(page_title="Wave - Analytics", layout="wide", page_icon="assets/logo.png")
st.image("assets/banner3.png", caption="banner image", use_container_width=True)

# -------------------- Session/Login Check --------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.error("You must be logged in.")
    if st.button("Go to Login"):
        st.switch_page("Home.py")
    st.stop()
    
# ------------------- DATABASE -------------------
DATA_DIR = os.path.join(BASE_DIR, "DATA")
DB_FILE = os.path.join(DATA_DIR, "intelligence_platform.db")

conn = connect_database(DB_FILE)
create_all_tables(conn)

# Domain selection
domain = st.sidebar.selectbox("Select Domain", ["Cybersecurity", "IT Operations", "Data Science"])

# Global variables
df_incidents = get_all_incidents(conn)
df_datasets = get_all_datasets(conn)
df_tickets = get_all_tickets(conn)


# ------------------- VIEW RECORDS -------------------
def view_records(conn, domain):
    st.markdown("""
    <style>
    .table-header {font: bold 26px "Segoe UI", Roboto, sans-serif; color:#0b3d91; border-bottom:3px solid #ff4b4b; margin-bottom:10px;}
    th {background:#0b3d91; color:#fff; padding:8px;}
    td {padding:6px; border-bottom:1px solid #ddd;}
    tr:hover {background:#f1f1f1;}
    </style>
    """, unsafe_allow_html=True)

    if domain == "Cybersecurity":
        st.markdown('<div class="table-header">🔒 Cyber Incidents</div>', unsafe_allow_html=True)

        severity_filter = st.multiselect(
            "Select Severity", ["Low", "Medium", "High", "Critical"],
            default=["Low", "Medium", "High", "Critical"]
        )
        status_filter = st.multiselect(
            "Select Status", ["Open", "Investigating", "Resolved", "Closed"],
            default=["Open", "Investigating", "Resolved", "Closed"]
        )

        filtered_df = df_incidents[
            df_incidents["severity"].isin(severity_filter) &
            df_incidents["status"].isin(status_filter)
        ]

        st.caption(f"{len(filtered_df)} incidents after filtering.")
        with st.expander("Filtered Incidents"):
            st.dataframe(filtered_df, use_container_width=True)

    elif domain == "IT Operations":
        st.markdown('<div class="table-header">💻 IT Tickets</div>', unsafe_allow_html=True)

        priority_filter = st.multiselect(
            "Select Priority", ["Low", "Medium", "High", "Critical"],
            default=["Low", "Medium", "High", "Critical"]
        )
        status_filter = st.multiselect(
            "Select Status", ["Open", "Investigating", "Resolved", "Closed"],
            default=["Open", "Investigating", "Resolved", "Closed"]
        )

        filtered_df = df_tickets[
            df_tickets["priority"].isin(priority_filter) &
            df_tickets["status"].isin(status_filter)
        ]

        st.caption(f"{len(filtered_df)} tickets after filtering.")
        with st.expander("Filtered Tickets"):
            st.dataframe(filtered_df, use_container_width=True, height=600)

    elif domain == "Data Science":
        st.markdown('<div class="table-header">📊 Data Science Datasets</div>', unsafe_allow_html=True)

        df_datasets["last_updated"] = pd.to_datetime(df_datasets["last_updated"], errors="coerce")

        category_filter = st.multiselect(
            "Category",
            df_datasets["category"].unique(),
            default=df_datasets["category"].unique()
        )

        min_records = int(df_datasets["record_count"].min())
        max_records = int(df_datasets["record_count"].max())

        record_range = st.slider(
            "Record Count Range", min_value=min_records, max_value=max_records, value=(min_records, max_records)
        )

        filtered_df = df_datasets[
            df_datasets["category"].isin(category_filter) &
            df_datasets["record_count"].between(record_range[0], record_range[1])
        ]

        st.caption(f"{len(filtered_df)} datasets after filtering.")
        with st.expander("Filtered Datasets"):
            st.dataframe(filtered_df, use_container_width=True)

# ------------------- DOMAIN VIS -------------------
def domain_visulization():

    # ---------------- CYBERSECURITY ----------------
    if domain == "Cybersecurity":
        tab1, tab2, tab3, tab4, tab5 = st.tabs(["Overview", "Bar Charts", "Line Charts", "Heatmaps", "Other"])

        with tab1:
            st.markdown("<h3 style='text-align: center;'>Cybersecurity Threat Insights</h3>", unsafe_allow_html=True)
            view_records(conn, domain)

            # Ensure date column is datetime
            df_incidents["date"] = pd.to_datetime(df_incidents["date"], errors="coerce", dayfirst=False)

            # Define last two dates in the dataset
            latest_date = df_incidents["date"].max()
            previous_date = latest_date - pd.Timedelta(days=1)

            # Compute counts for previous day
            prev_total = len(df_incidents[df_incidents["date"] == previous_date])
            prev_vuln = len(df_incidents[(df_incidents["date"] == previous_date) & df_incidents["severity"].isin(["High", "Critical"])])
            prev_active = len(df_incidents[(df_incidents["date"] == previous_date) & df_incidents["status"].isin(["Open", "Investigating"])])

            # Current counts
            curr_total = len(df_incidents)
            curr_vuln = len(df_incidents[df_incidents["severity"].isin(["High", "Critical"])])
            curr_active = len(df_incidents[df_incidents["status"].isin(["Open", "Investigating"])])

            # Display with deltas
            col1, col2, col3 = st.columns(3)
            col1.metric("Threats Detected", curr_total, delta=f"{curr_total - prev_total:+d}")
            col2.metric("High-Risk Vulnerabilities", curr_vuln, delta=f"{curr_vuln - prev_vuln:+d}")
            col3.metric("Active Incidents", curr_active, delta=f"{curr_active - prev_active:+d}")

        with tab2:
            st.subheader("Cybersecurity Threat Insights")

            # Bar Chart: Incidnets Type count
            df_type = get_incidents_by_type_count(conn)
            fig_type = px.bar(
                df_type, x="incident_type", y="count", color="incident_type",
                title="Total Incidents by Type", text="count"
            )
            # Display Graph
            st.plotly_chart(fig_type, use_container_width=True)

            # Bar Chart: Unresolved incidents Type count
            df_unresolved = unresolved_incidents_by_type(conn)
            fig_unresolved = px.bar(
                df_unresolved, x="incident_type", y="unresolved_cases", color="incident_type",
                title="Unresolved Incidents by Type", text="unresolved_cases"
            )
            #  Display Graph
            st.plotly_chart(fig_unresolved, use_container_width=True)


        with tab3:
            df = get_incident_trend(conn)
            st.altair_chart(
                alt.Chart(df).mark_line(point=True).encode(
                    x='incident_type', y='total_incidents',
                    tooltip=['incident_type', 'total_incidents']
                ).properties(height=400, title='Incident Trends by Type'),
                use_container_width=True
            )
            # Fetch phishing trend from DB
            # 📊 Phishing spike over time 

            # Phishing trend aggregation
            phishing_trend = (
                df_incidents[df_incidents["incident_type"] == "Phishing"]
                .assign(date=pd.to_datetime(df_incidents["date"], dayfirst=True, errors="coerce"))
                .groupby(pd.Grouper(key="date", freq="M"))
                .size()
                .rename('count')
                .reset_index()
            )

            fig = px.line(
                phishing_trend,
                x="date",
                y="count",
                markers=True,
                title="📈 Phishing Incidents Over Time",
                labels={'date': 'Month', 'count': 'Number of Phishing Incidents'}
            )
            st.plotly_chart(fig, use_container_width=True)



        with tab4:
            df = df_incidents[['incident_type', 'severity']]
            heatmap_data = df.groupby(['incident_type', 'severity']).size().reset_index(name='count')

            # Heatmap 1
            heatmap = alt.Chart(heatmap_data).mark_rect().encode(
                x='incident_type', y='severity',
                color=alt.Color('count', scale=alt.Scale(scheme='reds')),
                tooltip=['incident_type', 'severity', 'count']
            ).properties(height=400, title='Heatmap of Cyber Incidents')
            st.altair_chart(heatmap, use_container_width=True)

            # Heatmap 2
            df2 = get_high_severity_by_status(conn)
            heatmap2 = alt.Chart(df2).mark_rect().encode(
                x="status", y="count", color="count"
            ).properties(height=300, title="High Severity Incidents by Status")
            st.altair_chart(heatmap2, use_container_width=True)
        
        with tab5:
            df_bottleneck = get_incident_types_with_many_cases(conn, min_count=5)
            fig_treemap = px.treemap(
                df_bottleneck,
                path=["incident_type"],  # hierarchy — single level here
                values="count",
                color="count",
                color_continuous_scale="pinkyl",
                title="Incident Types Causing Response Bottlenecks"
            )
            st.plotly_chart(fig_treemap, use_container_width=True)
            
    # ---------------- IT OPERATIONS ----------------
    elif domain == "IT Operations":

        staff_df, status_df = get_ticket_delays(conn)
        trend_df = get_ticket_trend(conn)

        tab1, tab2, tab3, tab4, tab5 = st.tabs(["Overview", "Bar Charts", "Line Charts", "Heatmaps", "Other"])

        with tab1:
            st.markdown("<h3 style='text-align: center;'>IT Ticket Insights</h3>", unsafe_allow_html=True)
            view_records(conn, domain)

            col1, col2, col3 = st.columns(3)
            col1.metric("Total Tickets", len(df_tickets))
            col2.metric("Unresolved Tickets", df_tickets["resolved_date"].isna().sum())
            col3.metric("High Priority", (df_tickets["priority"] == "High").sum())

        with tab2:
            st.subheader("IT Ticket Delay Insights")

            # Bar 1
            staff_chart = alt.Chart(staff_df).mark_bar().encode(
                x="assigned_to", y="unresolved_count", tooltip=["assigned_to", "unresolved_count"]
            ).properties(title="Unresolved Tickets by Staff", height=350)
            st.altair_chart(staff_chart, use_container_width=True)

            # Bar 2
            status_chart = alt.Chart(status_df).mark_bar().encode(
                x="status", y="unresolved_count"
            ).properties(title="Unresolved Tickets by Status", height=350)
            st.altair_chart(status_chart, use_container_width=True)

            # Priority distribution
            priority_df = df_tickets.groupby("priority").size().reset_index(name="count")
            priority_chart = alt.Chart(priority_df).mark_bar().encode(
                x="priority", y="count"
            ).properties(title="Ticket Priority Distribution", height=350)
            st.altair_chart(priority_chart, use_container_width=True)

        with tab3:
            line_chart = alt.Chart(trend_df).mark_line(point=True).encode(
                x="created_date", y="Tickets Created"
            ).properties(height=350, title="Daily Ticket Creation Trend")
            st.altair_chart(line_chart, use_container_width=True)

        with tab4:
            # Heatmap
            st.subheader("Unresolved Tickets Heatmap")
            heatmap = alt.Chart(status_df).mark_rect().encode(
                x="status", y="unresolved_count", color="unresolved_count"
            ).properties(height=300, title="Unresolved Tickets Heatmap")
            st.altair_chart(heatmap, use_container_width=True)

            st.subheader(" Ticket Priority vs Category")
            heat_df = df_tickets.groupby(["priority", "category"]).size().reset_index(name="count")

            if not heat_df.empty:
                hmap = alt.Chart(heat_df).mark_rect().encode(
                    x='category', y='priority', color='count'
                ).properties(height=300)
                st.altair_chart(hmap, use_container_width=True)

        with tab5:
            st.subheader("Cumulative Tickets Resolved Over Time")

            df_tickets['resolved_date'] = pd.to_datetime(df_tickets['resolved_date'], errors='coerce')
            resolved_trend = df_tickets.dropna(subset=['resolved_date']).groupby('resolved_date').size().cumsum().reset_index(name='Cumulative Resolved')

            if not resolved_trend.empty:
                cumulative_line = alt.Chart(resolved_trend).mark_line(point=True, color="#9467bd").encode(
                    x='resolved_date', y='Cumulative Resolved'
                ).properties(height=300)
                st.altair_chart(cumulative_line, use_container_width=True)


            priority_counts = df_tickets['priority'].value_counts().reset_index()
            priority_counts.columns = ['priority', 'count']

            fig = px.pie(
                priority_counts, names='priority', values='count',
                hole=0.5,
                color_discrete_map={ 'Low':'#1f77b4', 'Medium':'#ff7f0e', 'High':'#d62728', 'Critical':'#9467bd' }, title='Ticket Priority Distribution'
            )

            
            fig.update_traces(
                textinfo='percent+label',
                marker=dict(line=dict(color='#000000', width=2))
            )
            st.plotly_chart(fig, use_container_width=True)

# ---------------- DATA GOVERNANCE & DISCOVERY ----------------
    elif domain == "Data Science":
        tab1, tab2, tab3, tab4, tab5 = st.tabs(["Overview", "Storage", "Distribution", "Analysis", "Explorer"])

        # ----------------------- TAB 1: Overview & KPIs -----------------------
        with tab1:
            st.markdown("<h3 style='text-align: center;'>Data Science Insights</h3>", unsafe_allow_html=True)
            
            try:
                df_datasets = get_all_datasets(conn)
            except Exception as e:
                st.error(f"Failed to load datasets: {e}")
                df_datasets = pd.DataFrame()
            
            # Calculate previous snapshot (for example, based on previous day)
            # If your df_datasets has a 'last_updated' date column, we can use that
            df_datasets["last_updated"] = pd.to_datetime(df_datasets["last_updated"], errors="coerce")
            previous_df = df_datasets[df_datasets["last_updated"] < df_datasets["last_updated"].max()]

            # Previous values
            prev_total_datasets = len(previous_df)
            prev_total_records = previous_df["record_count"].sum() if "record_count" in previous_df else 0
            prev_total_size_mb = previous_df["file_size_mb"].sum() if "file_size_mb" in previous_df else 0
            prev_avg_records = int(previous_df["record_count"].mean()) if "record_count" in previous_df else 0
            prev_largest_dataset = int(previous_df['record_count'].max()) if "record_count" in previous_df else 0

            # Current values
            total_datasets = len(df_datasets)
            total_records = df_datasets["record_count"].sum() if "record_count" in df_datasets else 0
            total_size_mb = df_datasets["file_size_mb"].sum() if "file_size_mb" in df_datasets else 0
            avg_records = int(df_datasets["record_count"].mean()) if "record_count" in df_datasets else 0
            largest_dataset = int(df_datasets['record_count'].max()) if "record_count" in df_datasets else 0
            most_recent = df_datasets.sort_values("last_updated", ascending=False).iloc[0]["dataset_name"] if not df_datasets.empty and "last_updated" in df_datasets else "N/A"

            # Display KPIs with deltas
            col1, col2, col3 = st.columns(3)
            col1.metric("Datasets", total_datasets, delta=f"{total_datasets - prev_total_datasets:+d}")
            col2.metric("Total Records", total_records, delta=f"{total_records - prev_total_records:+d}")
            col3.metric("Total Size (MB)", f"{total_size_mb:.1f}", delta=f"{total_size_mb - prev_total_size_mb:+.1f}")

            col4, col5, col6 = st.columns(3)
            col4.metric("Avg Records/Dataset", avg_records, delta=f"{avg_records - prev_avg_records:+d}")
            col5.metric("Largest Dataset (rows)", largest_dataset, delta=f"{largest_dataset - prev_largest_dataset:+d}")
            col6.metric("Most Recent", most_recent)  # cannot have a numeric delta here


            st.write("---")

        # ----------------------- TAB 2: Storage & Resource Usage -----------------------
        with tab2:
            st.markdown("### 💾 Top Resource-Consuming Datasets")
            df_usage = display_resource_usage(conn)
            if not df_usage.empty:
                st.dataframe(df_usage.head(10), use_container_width=True)

                fig_usage = px.bar(
                    df_usage.head(10),
                    x="dataset_name",
                    y="file_size_mb",
                    title="Top Datasets by File Size (MB)",
                    height=350
                )
                st.plotly_chart(fig_usage, use_container_width=True)

                # Download CSV
                file_path = "top_datasets.csv"
                df_usage.head(10).to_csv(file_path, index=False)
                with open(file_path, "rb") as f:
                    st.download_button("Download Top 10 Datasets CSV", f, file_name="top_datasets.csv", mime="text/csv")
            else:
                st.info("No storage usage data available.")

            st.write("---")

        # ----------------------- TAB 3: Distribution -----------------------
        with tab3:
            st.markdown("### Dataset Source & Category Breakdown")
            df_sources = list_datasets_by_source(conn)
            tab_sources, tab_category = st.tabs(["Datasets by Source", "Category Distribution"])

            with tab_sources:
                if not df_sources.empty:
                    fig_src = px.bar(df_sources, x="source", y="dataset_count", title="Datasets by Source", height=450)
                    st.plotly_chart(fig_src, use_container_width=True)
                else:
                    st.info("No source data available.")

            with tab_category:
                if not df_datasets.empty and "category" in df_datasets.columns:
                    fig_cat = px.pie(df_datasets["category"].value_counts().rename_axis("category").reset_index(name="count"),
                                    names="category",
                                    values="count",
                                    title="Category Distribution",
                                    hole=0.4)
                    st.plotly_chart(fig_cat, use_container_width=True)
                else:
                    st.info("No category data available.")

        # ----------------------- TAB 4: Analysis (Quality + Resource) -----------------------
        with tab4:
            st.markdown("### 📈 Dataset Growth & Quality Insights")
            if not df_datasets.empty and "record_count" in df_datasets.columns:
                df_sim = df_datasets.sort_values("record_count").reset_index(drop=True)
                df_sim["epoch"] = df_sim.index + 1

                # Quality issues
                issues = get_quality_issues(conn)
                df_sim["has_issue"] = df_sim["dataset_name"].isin(issues["dataset_name"]) if not issues.empty else False

                # Line chart: dataset growth proxy
                fig_train = px.line(
                    df_sim,
                    x="epoch",
                    y="record_count",
                    color="has_issue",
                    markers=True,
                    title="Dataset Size Growth & Quality Issues",
                    labels={"record_count": "Record Count", "epoch": "Dataset Index", "has_issue": "Missing Metadata"},
                    color_discrete_map={True: "red", False: "green"}
                )
                st.plotly_chart(fig_train, use_container_width=True)
                st.caption("Red = datasets with missing metadata; Green = complete datasets")
                
                # Scatter plot: file size vs records
                #fig_scatter = px.scatter(
                   # df_sim,
                    #x="record_count",
                    #y="file_size_mb",
                    #color="has_issue",
                    #hover_data=["dataset_name", "category", "source"],
                    #title="File Size vs Record Count (Resource Consumption)",
                    #color_discrete_map={True: "red", False: "green"},
                    #size="file_size_mb"
                #)
                #st.plotly_chart(fig_scatter, use_container_width=True)
            #else:
               #st.info("No datasets available for analysis.")
                

        # ----------------------- TAB 5: Explorer -----------------------
            with tab5:
                view_records(conn, domain)

# Run
domain_visulization()
# ------------------- LOGOUT -------------------
st.divider()
if st.button("Log Out"):
    st.session_state.logged_in = False
    st.success("Logged out!")
    st.switch_page("Home.py")

