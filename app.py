import streamlit as st
import pandas as pd
import json
from transformers import pipeline
import plotly.express as px
from wordcloud import WordCloud
import matplotlib.pyplot as plt

st.set_page_config(page_title="Brand Dashboard 2023", layout="wide")

# 1. LOAD DATA (Updated for the new JSON structure)
@st.cache_data
def load_data():
    try:
        with open('scraped_data.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        st.error("scraped_data.json not found. Please run scraper.py first!")
        st.stop()

# 2. LOAD AI MODEL
@st.cache_resource
def load_model():
    try:
        return pipeline("sentiment-analysis", 
                        model="distilbert-base-uncased-finetuned-sst-2-english", 
                        device=-1)
    except Exception as e:
        st.error(f"AI Model Error: {e}")
        return None

data_bundle = load_data()
sentiment_task = load_model()

# --- SIDEBAR ---
st.sidebar.header("Navigation")
page = st.sidebar.radio("Select Section", ["Products", "Testimonials", "Reviews"])

# --- PAGE 1: PRODUCTS ---
if page == "Products":
    st.header("🛒 Scraped Product Catalog")
    st.write("Data sourced from: https://web-scraping.dev/products")
    
    prod_df = pd.DataFrame(data_bundle["products"])
    
    # Visualizing as Cards
    cols = st.columns(3)
    for i, row in prod_df.iterrows():
        with cols[i % 3]:
            st.info(f"**{row['name']}**")
            st.write(f"Price: {row['price']}")
    
    st.subheader("Raw Product Data")
    st.dataframe(prod_df)

# --- PAGE 2: TESTIMONIALS ---
elif page == "Testimonials":
    st.header("💬 Customer Testimonials")
    st.write("Data sourced from: https://web-scraping.dev/testimonials")
    
    for t in data_bundle["testimonials"]:
        with st.chat_message("user"):
            st.write(t["text"])

# --- PAGE 3: REVIEWS (AI ANALYSIS) ---
elif page == "Reviews":
    st.header("📊 Monthly Sentiment Analysis")
    
    # Convert reviews to DataFrame
    df = pd.DataFrame(data_bundle["reviews"])
    df['date'] = pd.to_datetime(df['date'])
    
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    selected_month = st.select_slider("Select Month (2023)", options=months)
    
    month_idx = months.index(selected_month) + 1
    filtered_df = df[df['date'].dt.month == month_idx].copy()
    
    if sentiment_task and not filtered_df.empty:
        # Run AI Sentiment
        results = sentiment_task(filtered_df['review'].tolist())
        filtered_df['Sentiment'] = [res['label'] for res in results]
        filtered_df['Confidence'] = [res['score'] for res in results]
        
        # BONUS: Word Cloud
        st.subheader(f"Key Themes in {selected_month}")
        text = " ".join(review for review in filtered_df['review'])
        wc = WordCloud(width=800, height=400, background_color='white').generate(text)
        
        fig_wc, ax = plt.subplots()
        ax.imshow(wc, interpolation='bilinear')
        ax.axis("off")
        st.pyplot(fig_wc)
        
        # Charts
        st.subheader("Sentiment Distribution")
        fig = px.bar(filtered_df['Sentiment'].value_counts().reset_index(), 
                     x='Sentiment', y='count', color='Sentiment',
                     color_discrete_map={'POSITIVE': 'blue', 'NEGATIVE': 'red'})
        st.plotly_chart(fig)
        
        st.metric("Avg AI Confidence", f"{filtered_df['Confidence'].mean():.2%}")
        st.dataframe(filtered_df)
    else:
        st.warning(f"No reviews found for {selected_month}.")