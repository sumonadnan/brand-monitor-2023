import streamlit as st
import pandas as pd
import json
from transformers import pipeline  # Ensure this is line 4 or 5
import plotly.express as px
from wordcloud import WordCloud
import matplotlib.pyplot as plt

st.set_page_config(page_title="Brand Dashboard 2023", layout="wide")

# LOAD DATA
@st.cache_data
def load_data():
    df = pd.read_json('scraped_data.json')
    df['date'] = pd.to_datetime(df['date'])
    return df

# LOAD MODEL (With Error Handling)
@st.cache_resource
def load_model():
    try:
        # Adding device=-1 forces CPU use, which avoids many DLL errors
        return pipeline("sentiment-analysis", 
                        model="distilbert-base-uncased-finetuned-sst-2-english", 
                        device=-1)
    except Exception as e:
        st.error(f"AI Model Error: {e}")
        return None

# CRITICAL: Initialize 'df' so it exists for all sections
try:
    df = load_data()
except:
    st.error("Missing scraped_data.json. Please run scraper.py!")
    st.stop()

sentiment_task = load_model()

# --- SIDEBAR & PAGES ---
st.sidebar.header("Menu")
page = st.sidebar.radio("Select Section", ["Products", "Testimonials", "Reviews"])

if page in ["Products", "Testimonials"]:
    st.header(f"Data: {page}")
    st.dataframe(df)

elif page == "Reviews":
    st.header("Monthly Sentiment Analysis")
    
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    selected_month = st.select_slider("Select Month (2023)", options=months)
    
    month_idx = months.index(selected_month) + 1
    filtered_df = df[df['date'].dt.month == month_idx].copy()
    
    if sentiment_task and not filtered_df.empty:
        # Perform sentiment analysis
        results = sentiment_task(filtered_df['review'].tolist())
        filtered_df['Sentiment'] = [res['label'] for res in results]
        filtered_df['Confidence'] = [res['score'] for res in results]
        
        # --- BONUS SECTION: Word Cloud ---
        from wordcloud import WordCloud
        import matplotlib.pyplot as plt

        st.subheader(f"Key Themes in {selected_month}")
        # Combine all reviews into one text block
        text = " ".join(review for review in filtered_df['review'])
        
        # Generate the cloud
        wc = WordCloud(width=800, height=400, background_color='white', colormap='viridis').generate(text)
        
        # Plot the cloud
        fig_wc, ax = plt.subplots()
        ax.imshow(wc, interpolation='bilinear')
        ax.axis("off")
        st.pyplot(fig_wc)
        # ---------------------------------

        # CHART
        fig = px.bar(filtered_df['Sentiment'].value_counts().reset_index(), 
                     x='Sentiment', y='count', color='Sentiment')
        st.plotly_chart(fig)
        st.metric("Avg Confidence", f"{filtered_df['Confidence'].mean():.2%}")
        st.dataframe(filtered_df)