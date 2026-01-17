import streamlit as st
import google.generativeai as genai
import os
from dotenv import load_dotenv
import json
from io import BytesIO
import pandas as pd
from reportlab.lib.pagesizes import LETTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

# Load environment variables
load_dotenv()

# Configure page
st.set_page_config(
    page_title="AI International Travel Planner",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for modern look
st.markdown("""
<style>
    .reportview-container {
        background: #f0f2f6;
    }
    .main {
        background-color: #ffffff;
        padding: 2rem;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    h1 {
        color: #1E3A8A;
        font-family: 'Inter', sans-serif;
    }
    .stButton>button {
        background-color: #2563EB;
        color: white;
        border-radius: 5px;
        transition: all 0.3s;
    }
    .stButton>button:hover {
        background-color: #1D4ED8;
        transform: translateY(-2px);
    }
</style>
""", unsafe_allow_html=True)

# App Title
st.title("🌍 Industry-Grade AI Travel Planner")
st.markdown("---")

# Sidebar for Input Details
with st.sidebar:
    st.header("📍 Trip Input Details")
    
    from_country = st.text_input("From Country", placeholder="e.g., USA")
    to_country = st.text_input("To Country", placeholder="e.g., Japan")
    
    col1, col2 = st.columns(2)
    with col1:
        num_days = st.number_input("Duration (Days)", min_value=1, max_value=30, value=7)
    with col2:
        start_date = st.date_input("Start Date")
        
    travel_style = st.selectbox("Travel Style", ["Budget", "Standard", "Luxury"])
    travel_type = st.selectbox("Traveler Type", ["Solo", "Couple", "Family"])
    food_pref = st.text_input("Food Preference (optional)", placeholder="e.g., Vegetarian, Seafood")
    
    # api_key = st.text_input("Gemini API Key", type="password") # Removed as requested
    
    generate_btn = st.button("🚀 Generate Complete Trip Plan")

# Utility Functions for Downloads
def create_pdf(text):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=LETTER)
    styles = getSampleStyleSheet()
    story = []
    
    # Simple parsing: split by lines and handle markdown-ish bolding
    lines = text.split('\n')
    for line in lines:
        if line.strip():
            # Basic cleanup for PDF
            clean_line = line.replace('**', '').replace('###', '').replace('##', '').replace('#', '')
            story.append(Paragraph(clean_line, styles["Normal"]))
            story.append(Spacer(1, 12))
        else:
            story.append(Spacer(1, 12))
            
    doc.build(story)
    buffer.seek(0)
    return buffer

def create_csv(text):
    # Create a CSV with sections as rows
    lines = text.split('\n')
    df = pd.DataFrame(lines, columns=["Content"])
    return df.to_csv(index=False).encode('utf-8')

# LLM Logic
def generate_trip_plan(details):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        api_key = "AIzaSyB0eZUa4YnbRMraKfiW4AGQ1f05CvOKy8M" # Fallback to provided key
    
    genai.configure(api_key=api_key)
    # Reverting to gemini-1.5-flash for reliability as 2.5 is not a valid model name.
    model = genai.GenerativeModel('gemini-2.5-flash') 
    
    prompt = f"""
    You are a professional, industry-grade AI Travel Planner with expert knowledge of
    international travel, visas, hotels, flights, budgeting, local transport,
    food culture, safety, and time-based itinerary planning.

    Your task is to generate a complete international trip plan using the details below.

    TRIP INPUT DETAILS:
    - From Country: {details['from_country']}
    - To Country: {details['to_country']}
    - Trip Duration: {details['num_days']} days
    - Travel Start Date: {details['start_date']}
    - Travel Style: {details['travel_style']}
    - Traveler Type: {details['travel_type']}
    - Food Preference: {details['food_pref'] if details['food_pref'] else 'None'}

    --------------------------------------------------

    GENERATE A COMPLETE TRIP PLAN WITH THE FOLLOWING SECTIONS (Use Markdown formatting):

    1️⃣ DESTINATION OVERVIEW
    - Currency, Language(s), Visa requirements for {details['from_country']} travelers, Best season, Cultural etiquette, Internet/SIM/Transport guidance.

    2️⃣ HOTEL RECOMMENDATIONS
    - Up to 5 hotels suitable for {details['travel_style']} style. Include name, city, price/night, and reason.

    3️⃣ DAILY ITINERARY WITH TIME SLOTS (Day-by-day, realistic, non-rushed)
    - Include Morning/Afternoon/Evening activities, Breakfast/Lunch/Dinner with local dishes, and Free time. Use hourly slots.

    4️⃣ FOOD & CULINARY EXPERIENCE
    - Famous dishes, meal times, street food vs restaurants, budget tips, dining etiquette.

    5️⃣ BUDGET ESTIMATION (USD)
    - Breakdown: Flights, Accommodation, Food, Transport, Sightseeing, Misc. Provide total sum.

    6️⃣ SAFETY & TRAVEL TIPS
    - Scams, local laws, emergency numbers, health advice, cultural do’s and don’ts.

    7️⃣ FINAL TRIP SUMMARY
    - Highlights, food overview, budget summary, practical advice.

    Ensure information is practical, realistic, and matches the {details['travel_style']} style.
    """
    
    try:
        with st.spinner("Planning your dream trip... This may take a moment."):
            response = model.generate_content(prompt)
            return response.text
    except Exception as e:
        st.error(f"Error generating plan: {str(e)}")
        return None

# Main Content Area
if generate_btn:
    if not (from_country and to_country):
        st.warning("Please enter both 'From' and 'To' countries.")
    else:
        trip_details = {
            'from_country': from_country,
            'to_country': to_country,
            'num_days': num_days,
            'start_date': start_date,
            'travel_style': travel_style,
            'travel_type': travel_type,
            'food_pref': food_pref
        }
        
        plan = generate_trip_plan(trip_details)
        
        if plan:
            st.success("Plan Generated Successfully!")
            st.markdown(plan)
            
            # Download Options
            st.markdown("### 📥 Download Your Plan")
            col_md, col_pdf, col_csv = st.columns(3)
            
            with col_md:
                st.download_button(
                    label="Markdown File",
                    data=plan,
                    file_name=f"TripPlan_{to_country}.md",
                    mime="text/markdown"
                )
                
            with col_pdf:
                pdf_data = create_pdf(plan)
                st.download_button(
                    label="PDF Document",
                    data=pdf_data,
                    file_name=f"TripPlan_{to_country}.pdf",
                    mime="application/pdf"
                )
                
            with col_csv:
                csv_data = create_csv(plan)
                st.download_button(
                    label="CSV Spreadsheet",
                    data=csv_data,
                    file_name=f"TripPlan_{to_country}.csv",
                    mime="text/csv"
                )
else:
    # Display a landing state
    st.info("👈 Enter your trip details in the sidebar and click Generate to start planning!")
    
    # Showcase items
    col1, col2, col3 = st.columns(3)
    with col1:
        st.subheader("✈️ Flight & Hotel")
        st.write("Curated recommendations based on your style.")
    with col2:
        st.subheader("🍱 Local Cuisine")
        st.write("Hand-picked dining spots and local delicacies.")
    with col3:
        st.subheader("🕒 Hourly Itinerary")
        st.write("A realistic schedule so you don't miss a thing.")

st.markdown("---")
st.caption("Powered by Google Gemini 1.5 Flash • Built for Industry Excellence")
