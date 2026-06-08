import streamlit as st
from groq import Groq
import pandas as pd
import numpy as np
import sqlite3
import hashlib
from datetime import datetime
import urllib.parse
from fpdf import FPDF 

# --- 1. DATABASE SETUP ---
def init_db():
    conn = sqlite3.connect('skyguide.db')
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS users (name TEXT, email TEXT PRIMARY KEY, password TEXT)')
    c.execute('''CREATE TABLE IF NOT EXISTS bookings 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT, city TEXT, item_type TEXT, 
                  details TEXT, date TEXT)''')
    c.execute('CREATE TABLE IF NOT EXISTS reviews (email TEXT, city TEXT, rating INTEGER, comment TEXT, date TEXT)')
    conn.commit()
    conn.close()

def hash_pass(password):
    return hashlib.sha256(str.encode(password)).hexdigest()

init_db()

# --- 2. SESSION STATE ---
if "logged_in" not in st.session_state: st.session_state.logged_in = False
if "user_email" not in st.session_state: st.session_state.user_email = ""
if "planned_city" not in st.session_state: st.session_state.planned_city = ""
if "itinerary_text" not in st.session_state: st.session_state.itinerary_text = ""
if "chat_history" not in st.session_state: st.session_state.chat_history = []

# --- 3. UI STYLE ---
st.set_page_config(page_title="SkyGuide Travel", layout="wide", page_icon="✈️")
st.markdown("""
    <style>
    .stApp { background-color: #F7F9FB !important; }
    [data-testid="stSidebar"] { background-color: #FFFFFF !important; border-right: 1px solid #E0E0E0; }
    .stButton>button { background-color: #006D5B !important; color: white !important; border-radius: 12px !important; }
    .link-card { background-color: white; padding: 20px; border-radius: 15px; border: 1px solid #E0E0E0; margin-bottom: 15px; box-shadow: 2px 2px 5px rgba(0,0,0,0.05); text-align: center; }
    .weather-card { background: linear-gradient(135deg, #006D5B, #00A693); color: white; padding: 15px; border-radius: 12px; text-align: center; }
    .city-img { border-radius: 20px; margin-bottom: 20px; width: 100%; max-height: 400px; object-fit: cover; border: 3px solid #006D5B; }
    </style>
    """, unsafe_allow_html=True)

# API Setup (Apni Groq API Key yahan paste karein)
client = Groq(api_key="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")

# --- 4. PDF GENERATOR ---
def create_pdf(city, text):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16); pdf.cell(200, 10, txt=f"SkyGuide Travel Plan: {city}", ln=True, align='C')
    pdf.ln(10); pdf.set_font("Arial", size=11)
    clean_text = text.encode('latin-1', 'ignore').decode('latin-1')
    pdf.multi_cell(0, 8, txt=clean_text)
    return pdf.output(dest='S').encode('latin-1')

# --- 5. SIDEBAR NAVIGATION ---
with st.sidebar:
    st.markdown("## SkyGuide")
    st.image("https://cdn-icons-png.flaticon.com/512/826/826070.png", width=70)
    st.divider()
    
    if st.session_state.logged_in:
        st.write(f"Welcome, **{st.session_state.user_email}**")
        menu = st.radio("Features", ["🌍 AI Travel Planner", "🏨 Bookings & Services", "📜 My Trip History", "⭐ User Reviews", "💹 Currency Hub", "🤖 AI Travel Assistant"])
        if st.button("Logout"):
            st.session_state.logged_in = False
            st.rerun()
    else:
        st.info("Please login to access all features.")
        menu = "🔑 Login / Sign Up"

# --- 6. PAGES ---
if menu == "🔑 Login / Sign Up":
    st.title("Welcome to SkyGuide")
    t1, t2 = st.tabs(["Login", "Register"])
    with t1:
        u_l = st.text_input("Email", key="login_email")
        p_l = st.text_input("Password", type="password", key="login_pass")
        if st.button("Sign In"):
            conn = sqlite3.connect('skyguide.db')
            res = conn.execute('SELECT password FROM users WHERE email=?', (u_l,)).fetchone()
            if res and res[0] == hash_pass(p_l):
                st.session_state.logged_in = True
                st.session_state.user_email = u_l
                st.rerun()
            else: st.error("Invalid credentials.")
    with t2:
        rn = st.text_input("Full Name", key="reg_name")
        re = st.text_input("Email Address", key="reg_email")
        rp1 = st.text_input("Set Password", type="password", key="reg_p1")
        rp2 = st.text_input("Confirm Password", type="password", key="reg_p2")
        if st.button("Create Account"):
            if rp1 == rp2 and re and rn:
                conn = sqlite3.connect('skyguide.db')
                try:
                    conn.execute('INSERT INTO users VALUES (?,?,?)', (rn, re, hash_pass(rp1)))
                    conn.commit()
                    st.success("Account created! Please switch to Login tab.")
                except: st.error("User already exists.")
            else: st.error("Check passwords or empty fields.")

elif menu == "🌍 AI Travel Planner":
    st.title("Personalized AI Itinerary Generator")
    col1, col2 = st.columns(2)
    with col1:
        city_in = st.text_input("Destination City", value=st.session_state.planned_city)
        days = st.slider("Duration (Days)", 1, 365, 5)
        style = st.selectbox("Style", [ "Family", "Adventure", "Business", "Luxury" , "Romantic"])
    with col2:
        adults = st.number_input("Adults", 1, 10, 2)
        kids = st.number_input("Children", 0, 10, 0)
        curr = st.selectbox("Currency", ["PKR", "USD", "AED", "EUR"])

    if st.button("🚀 Generate Full Itinerary"):
        if city_in:
            with st.spinner("AI is planning your trip..."):
                st.session_state.planned_city = city_in
                prompt = f"Plan a {days} day {style} trip to {city_in} for {adults} adults and {kids} kids in {curr}. Include seasonal weather info and packing advice."
                res = client.chat.completions.create(model="llama-3.3-70b-versatile", messages=[{"role":"user","content":prompt}])
                st.session_state.itinerary_text = res.choices[0].message.content
        else: st.warning("Enter a destination first.")

    if st.session_state.itinerary_text:
        # Show a beautiful city-themed image
        st.markdown(f'<img src="https://images.unsplash.com/photo-1469854523086-cc02fe5d8800?q=80&w=1200&auto=format&fit=crop" class="city-img">', unsafe_allow_html=True)
        st.info(st.session_state.itinerary_text)
        
        # PDF Download Button
        pdf_data = create_pdf(st.session_state.planned_city, st.session_state.itinerary_text)
        st.download_button("📥 Save Plan as PDF", data=pdf_data, file_name=f"SkyGuide_{st.session_state.planned_city}.pdf")
        
        # --- RATING & FEEDBACK OPTION ---
        st.divider()
        with st.form("feedback_form"):
            st.subheader("⭐ Rate this AI Plan")
            rat = st.select_slider("Select Rating", options=[1, 2, 3, 4, 5], value=5)
            msg = st.text_area("Share your feedback with us")
            if st.form_submit_button("Submit Feedback"):
                conn = sqlite3.connect('skyguide.db')
                conn.execute('INSERT INTO reviews VALUES (?,?,?,?,?)', (st.session_state.user_email, st.session_state.planned_city, rat, msg, str(datetime.now().date())))
                conn.commit()
                st.success("Thank you! Your review has been saved.")

elif menu == "🏨 Bookings & Services":
    if not st.session_state.planned_city: st.warning("Please generate a travel plan first!")
    else:
        city = st.session_state.planned_city; enc = urllib.parse.quote(city)
        st.title(f"Explore Services for {city}")
        t1, t2, t3, t4 = st.tabs(["🏨 Stay & Flights", "🚆 Transport", "🍴 Dining", "🌤️ 5-Day Forecast"])
        
        with t1:
            st.markdown(f'''
                <div class="link-card">
                    <img src="https://upload.wikimedia.org/wikipedia/commons/b/be/Booking.com_logo.svg" width="130"><br><br>
                    <a href="https://www.booking.com/searchresults.html?ss={enc}" target="_blank" style="text-decoration:none; color:#006D5B; font-weight:bold;">🏨 Search Hotels</a>
                </div>
                <div class="link-card">
                    <img src="https://upload.wikimedia.org/wikipedia/commons/2/24/Skyscanner_Logo_2019.svg" width="130"><br><br>
                    <a href="https://www.skyscanner.net/transport/flights-from/anywhere/to/{enc}" target="_blank" style="text-decoration:none; color:#006D5B; font-weight:bold;">✈️ Search Flights</a>
                </div>
            ''', unsafe_allow_html=True)
        
        with t2:
            st.markdown(f'''
                <div class="link-card">
                    <img src="https://cdn-icons-png.flaticon.com/512/854/854878.png" width="50"><br><br>
                    <b>Local Transport:</b> <a href="https://www.google.com/maps/search/metro+train+stations+in+{enc}" target="_blank">View Metro & Bus Stops</a>
                </div>
            ''', unsafe_allow_html=True)
            
        with t3:
            st.markdown(f'''
                <div class="link-card">
                    <img src="https://cdn-icons-png.flaticon.com/512/1046/1046771.png" width="50"><br><br>
                    <b>Top Dining:</b> <a href="https://www.google.com/maps/search/restaurants+in+{enc}" target="_blank">View Best Restaurants</a>
                </div>
            ''', unsafe_allow_html=True)

        with t4:
            st.subheader(f"Forecast for {city}")
            cols = st.columns(5)
            days_list = ["Mon", "Tue", "Wed", "Thu", "Fri"]
            for i, d in enumerate(cols):
                with d:
                    st.markdown(f'<div class="weather-card"><b>{days_list[i]}</b><br>☀️<br>24°C / 18°C</div>', unsafe_allow_html=True)

elif menu == "📜 My Trip History":
    st.title("Your Travel Logs")
    conn = sqlite3.connect('skyguide.db')
    df = pd.read_sql_query("SELECT city, item_type, date FROM bookings WHERE email=?", conn, params=(st.session_state.user_email,))
    if not df.empty: st.table(df)
    else: st.info("No activity logs found.")

elif menu == "⭐ User Reviews":
    st.title("Community Reviews")
    conn = sqlite3.connect('skyguide.db')
    revs = pd.read_sql_query("SELECT * FROM reviews", conn)
    if not revs.empty:
        for _, r in revs.iterrows():
            st.markdown(f"**📍 {r['city']}** | {'⭐'*r['rating']} | *{r['date']}*\n\n{r['comment']}"); st.divider()
    else: st.info("No reviews yet.")

elif menu == "💹 Currency Hub":
    st.title("Live Currency Converter")
    rates = {"USD": 1.0, "PKR": 278.5, "AED": 3.67, "EUR": 0.92}
    c1, c2, c3 = st.columns(3)
    c1.metric("USD / PKR", "278.50"); c2.metric("AED / PKR", "75.82"); c3.metric("EUR / PKR", "302.10")
    st.line_chart(np.random.randn(20, 2))
    amt = st.number_input("Amount", value=1.0); fr = st.selectbox("From", list(rates.keys())); to = st.selectbox("To", list(rates.keys()))
    st.success(f"Result: {(amt / rates[fr]) * rates[to]:.2f} {to}")

elif menu == "🤖 AI Travel Assistant":
    st.title("SkyGuide AI Assistant")
    for m in st.session_state.chat_history:
        with st.chat_message(m["role"]): st.write(m["content"])
    if p := st.chat_input("Ask me anything about your trip..."):
        st.session_state.chat_history.append({"role": "user", "content": p})
        with st.chat_message("user"): st.write(p)
        resp = client.chat.completions.create(model="llama-3.3-70b-versatile", messages=[{"role":"user","content":p}])
        msg = resp.choices[0].message.content
        st.session_state.chat_history.append({"role": "assistant", "content": msg})
        with st.chat_message("assistant"): st.write(msg)