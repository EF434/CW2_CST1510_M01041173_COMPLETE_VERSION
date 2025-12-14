"""
Wave AI Assistant - Streamlit Frontend
Author: Emaan
Description: AI assistant dashboard for different domains (Cybersecurity, IT Operations, Data Science)
             Powered by OpenAI GPT models. Supports chat history, downloading conversations, and clearing chats.
"""

# -------------------- Imports --------------------
import os
import sys
import streamlit as st
from utils import get_assistant_prompt
from openai import OpenAI, APIConnectionError, APIStatusError, RateLimitError

# -------------------- Path Configuration --------------------
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.append(BASE_DIR)

from app.data.db import connect_database
from app.data.schema import create_all_tables
from app.data.users import get_user_by_username

# -------------------- Page Configuration --------------------
st.set_page_config(page_title="Wave - AI Assistant", layout="wide", page_icon="assets/logo.png")

# -------------------- OpenAI Client --------------------
client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])

# -------------------- Session/Login Check --------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.error("You must be logged in.")
    if st.button("Go to Login"):
        st.switch_page("Home.py")
    st.stop()

username = st.session_state.get("username")
if not username:
    st.error("Username not found in session.")
    st.stop()


# -------------------- Database Setup --------------------
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent  # go up 3 levels to match your DATA folder
DATA_DIR = Path(r"C:\CST1510\CW2_CST1510_M01041173\DATA")
USERS_FILE = DATA_DIR / "users.txt"
DB_FILE = DATA_DIR / "intelligence_platform.db"


# Create folder for downloaded chats
CHAT_DOWNLOAD_DIR = os.path.join(DATA_DIR, "chat_downloads")
os.makedirs(CHAT_DOWNLOAD_DIR, exist_ok=True)


# -------------------- Domain Selection --------------------
domain = st.sidebar.selectbox("Select Domain", ["Cybersecurity", "IT Operations", "Data Science"])
assistant_prompt = get_assistant_prompt(domain)


# -------------------- Initialize Session Chat --------------------
if "chat_history" not in st.session_state:
    st.session_state.chat_history = {}

user_key = f"{username}_{domain}"
if user_key not in st.session_state.chat_history:
    st.session_state.chat_history[user_key] = [{"role": "system", "content": assistant_prompt}]

messages = st.session_state.chat_history[user_key]

# -------------------- Custom Avatars --------------------
USER_ICON = "assets/user.png"          
ASSISTANT_ICON = "assets/chatbot.png"  

# -------------------- Domain Header --------------------
st.markdown(
    f"""
    <div style='font-weight: bold; font-size:28px; text-align:center; 
    color:#0b3d91; border-bottom:3px solid #ff4b4b; margin-top:20px;'>{domain} Chatbot
    </div>
    """,
    unsafe_allow_html=True
)
st.caption("Powered by GPT-4o")

# -------------------- Display Chat History in Expander --------------------
with st.expander("📜 Previous Chat History", expanded=False):
    for message in messages:
        if message["role"] != "system":
            avatar = USER_ICON if message["role"] == "user" else ASSISTANT_ICON
            with st.chat_message(message["role"], avatar=avatar):
                st.markdown(message["content"])

# -------------------- Sidebar Controls --------------------
with st.sidebar:
    st.subheader("Chat Controls")

    # Display message count
    message_count = len([m for m in messages if m["role"] != "system"])
    st.metric("Messages", message_count)

    # Clear chat button
    if st.button("🗑 Clear Chat", use_container_width=True):
        st.session_state.chat_history[user_key] = [{"role": "system", "content": assistant_prompt}]
        st.toast("Chat cleared!", icon="🧹")
        st.rerun()

    # ---- DOWNLOAD CHAT ----
    chat_filename = f"{username}_{domain}_chat.txt"
    chat_filepath = os.path.join(CHAT_DOWNLOAD_DIR, chat_filename)

    # Create the file using file handling
    with open(chat_filepath, "w", encoding="utf-8") as file:
        for m in messages:
            if m["role"] != "system":
                file.write(f"{m['role'].upper()}:\n{m['content']}\n\n")

    # Download button
    with open(chat_filepath, "rb") as file:
        st.sidebar.download_button(
            label="📥 Download Chat",
            data=file,
            file_name=chat_filename,
            mime="text/plain",
            use_container_width=True
        )   

    # Model selection
    model = st.selectbox("Model", ["gpt-4o", "gpt-4o-mini"], index=0)

    # Temperature selection
    temperature = st.slider(
        "Temperature", min_value=0.0, max_value=2.0, value=1.0, step=0.1,
        help="Higher values make output more random"
    )


# -------------------- User Input and AI Response --------------------
prompt = st.chat_input(f"Ask about {domain.lower()}...")

if prompt:
    with st.chat_message("user", avatar=USER_ICON ):
        st.markdown(prompt)

    # Display user message
    st.session_state.chat_history[user_key].append({"role": "user", "content": prompt})
    
    try:
        # OpenAI Streaming response
        with st.spinner("Thinking..."):
            completion = client.chat.completions.create(
                model=model,
                messages=st.session_state.chat_history[user_key],
                temperature=temperature,
                stream=True # enable streaming
            )

            # Display assistant streaming response
            with st.chat_message("assistant", avatar=USER_ICON):
                container = st.empty() 
                full_reply = "" 

                # Process each chunk as it arrives
                for chunk in completion:
                    delta = chunk.choices[0].delta
                    if delta.content: 
                        full_reply += delta.content 
                        container.markdown(full_reply + "▌") # add cursor affect

                # Remove cursor and show final response
                container.markdown(full_reply) 

            # Save complete assistant message
            st.session_state.chat_history[user_key].append({"role": "assistant", "content": full_reply})


    except APIConnectionError as e:
        st.error("Failed to connect to OpenAI API. Check your internet connection.")
        print(e.__cause__)
    except RateLimitError:
        st.error("Rate limit exceeded. Please wait and try again later.")
    except APIStatusError as e:
        st.error(f"OpenAI API returned an error: {e.status_code}")
        st.write(e.response)
    except Exception as e:
        st.error(f"An unexpected error occurred: {e}")

# ------------------- LOGOUT -------------------
st.divider()
if st.button("Log Out"):
    st.session_state.logged_in = False
    st.success("Logged out!")
    st.switch_page("Home.py")

