import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import seaborn as sns
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from wordcloud import WordCloud
from textblob import TextBlob
import warnings
warnings.filterwarnings('ignore')

# Page configuration
st.set_page_config(
    page_title="NexGen Logistics - Customer Experience Intelligence",
    page_icon="🚛",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Enhanced CSS for better colors and styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #ffffff;
        text-align: center;
        margin-bottom: 2rem;
        font-weight: bold;
        padding: 25px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 15px;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
    }
    
    /* Metric cards with better colors */
    .metric-card {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        padding: 1.5rem;
        border-radius: 12px;
        border-left: 5px solid #667eea;
        margin: 10px 0;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
    }
    
    /* Risk level colors */
    .risk-high {
        background: linear-gradient(135deg, #ff9a9e 0%, #fecfef 50%, #fecfef 100%);
        border-left-color: #ff4757;
    }
    .risk-medium {
        background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
        border-left-color: #ff6348;
    }
    .risk-low {
        background: linear-gradient(135deg, #a8edea 0%, #fed6e3 100%);
        border-left-color: #2ed573;
    }
    
    /* Sidebar styling */
    .sidebar .sidebar-content {
        background: linear-gradient(180deg, #2c3e50 0%, #3498db 100%);
    }
    
    /* Alert boxes */
    .stAlert {
        border-radius: 12px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
    }
    
    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 16px;
    }
    
    /* Button styling */
    .stButton > button {
        border-radius: 8px;
        border: none;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
        transition: all 0.3s ease;
    }
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.3);
    }
    
    /* Selectbox and multiselect styling */
    .stSelectbox > div > div {
        border-radius: 8px;
        border: 2px solid #667eea;
    }
    .stMultiSelect > div > div {
        border-radius: 8px;
        border: 2px solid #667eea;
    }
</style>
""", unsafe_allow_html=True)

# Data loading and preprocessing functions
@st.cache_data
def load_data():
    """Load all datasets and perform initial preprocessing"""
    try:
        # Load datasets
        orders = pd.read_csv('orders.csv')
        delivery_performance = pd.read_csv('delieveryperformance.csv')
        customer_feedback = pd.read_csv('customer_feedback.csv')
        cost_breakdown = pd.read_csv('cost_breakdown.csv')
        
        # Convert date columns
        orders['Order_Date'] = pd.to_datetime(orders['Order_Date'])
        customer_feedback['Feedback_Date'] = pd.to_datetime(customer_feedback['Feedback_Date'])
        
        return orders, delivery_performance, customer_feedback, cost_breakdown
    except Exception as e:
        st.error(f"❌ Error loading data: {str(e)}")
        st.info("Please ensure all CSV files are in the same directory as this app.")
        return None, None, None, None

@st.cache_data
def create_master_dataset(orders, delivery_performance, customer_feedback, cost_breakdown):
    """Create a comprehensive master dataset by merging all data sources"""
    
    # Start with orders as base
    master_df = orders.copy()
    
    # Merge delivery performance
    master_df = master_df.merge(delivery_performance, on='Order_ID', how='left')
    
    # Merge customer feedback
    master_df = master_df.merge(customer_feedback, on='Order_ID', how='left')
    
    # Merge cost breakdown
    master_df = master_df.merge(cost_breakdown, on='Order_ID', how='left')
    
    # Create derived features
    master_df['Delivery_Delay_Days'] = master_df['Actual_Delivery_Days'] - master_df['Promised_Delivery_Days']
    master_df['Is_Delayed'] = master_df['Delivery_Delay_Days'] > 0
    master_df['Has_Quality_Issue'] = master_df['Quality_Issue'] != 'Perfect'
    master_df['Has_Feedback'] = master_df['Rating'].notna()
    
    # Calculate total cost
    cost_columns = ['Fuel_Cost', 'Labor_Cost', 'Vehicle_Maintenance', 'Insurance', 
                   'Packaging_Cost', 'Technology_Platform_Fee', 'Other_Overhead']
    master_df['Total_Cost'] = master_df[cost_columns].sum(axis=1)
    
    # Customer risk scoring
    master_df['Customer_Risk_Score'] = calculate_risk_score(master_df)
    
    return master_df

def calculate_risk_score(df):
    """Calculate customer risk score based on multiple factors"""
    risk_score = np.zeros(len(df))
    
    # Rating-based risk (lower rating = higher risk)
    rating_risk = np.where(df['Rating'].notna(), 
                          (6 - df['Rating']) * 20, 30)
    
    # Delivery performance risk
    delay_risk = np.where(df['Delivery_Delay_Days'] > 0, 
                         df['Delivery_Delay_Days'] * 10, 0)
    
    # Quality issue risk
    quality_risk = np.where(df['Has_Quality_Issue'], 25, 0)
    
    # Cost efficiency risk
    cost_ratio = df['Total_Cost'] / df['Order_Value_INR']
    cost_risk = np.where(cost_ratio > 0.5, 20, 0)
    
    # Recommendation risk
    recommend_risk = np.where(df['Would_Recommend'] == 'No', 30, 0)
    
    risk_score = rating_risk + delay_risk + quality_risk + cost_risk + recommend_risk
    
    # Cap at 100
    risk_score = np.minimum(risk_score, 100)
    
    return risk_score

def sentiment_analysis(text):
    """Perform sentiment analysis on feedback text"""
    if pd.isna(text):
        return 'Neutral'
    
    try:
        blob = TextBlob(str(text))
        polarity = blob.sentiment.polarity
        
        if polarity > 0.1:
            return 'Positive'
        elif polarity < -0.1:
            return 'Negative'
        else:
            return 'Neutral'
    except:
        return 'Neutral'

def categorize_risk(score):
    """Categorize risk score into High, Medium, Low"""
    if score >= 70:
        return 'High'
    elif score >= 40:
        return 'Medium'
    else:
        return 'Low'

def main():
    # Header
    st.markdown('<h1 class="main-header">🚛 NexGen Logistics - Customer Experience Intelligence Dashboard</h1>', 
                unsafe_allow_html=True)
    
    # Load data
    orders, delivery_performance, customer_feedback, cost_breakdown = load_data()
    
    if orders is None:
        st.stop()
    
    # Create master dataset
    with st.spinner("🔄 Processing data..."):
        master_df = create_master_dataset(orders, delivery_performance, customer_feedback, cost_breakdown)
        
        # Add sentiment analysis
        if 'Feedback_Text' in master_df.columns:
            master_df['Sentiment'] = master_df['Feedback_Text'].apply(sentiment_analysis)
        
        # Add risk categories
        master_df['Risk_Category'] = master_df['Customer_Risk_Score'].apply(categorize_risk)
    
    # Sidebar filters
    st.sidebar.header("🔍 Dashboard Filters")
    
    # Date range filter
    date_range = st.sidebar.date_input(
        "📅 Select Date Range",
        value=[master_df['Order_Date'].min(), master_df['Order_Date'].max()],
        min_value=master_df['Order_Date'].min(),
        max_value=master_df['Order_Date'].max()
    )
    
    # Customer segment filter
    segments = st.sidebar.multiselect(
        "👥 Customer Segment",
        options=master_df['Customer_Segment'].unique(),
        default=master_df['Customer_Segment'].unique()
    )
    
    # Product category filter
    categories = st.sidebar.multiselect(
        "📦 Product Category",
        options=master_df['Product_Category'].unique(),
        default=master_df['Product_Category'].unique()
    )
    
    # Risk level filter
    risk_levels = st.sidebar.multiselect(
        "⚠️ Risk Level",
        options=['High', 'Medium', 'Low'],
        default=['High', 'Medium', 'Low']
    )
    
    # Apply filters
    if len(date_range) == 2:
        mask = (
            (master_df['Order_Date'] >= pd.to_datetime(date_range[0])) &
            (master_df['Order_Date'] <= pd.to_datetime(date_range[1])) &
            (master_df['Customer_Segment'].isin(segments)) &
            (master_df['Product_Category'].isin(categories)) &
            (master_df['Risk_Category'].isin(risk_levels))
        )
        filtered_df = master_df[mask]
    else:
        filtered_df = master_df
    
    # Key metrics row
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_orders = len(filtered_df)
        st.metric("📋 Total Orders", f"{total_orders:,}")
    
    with col2:
        avg_rating = filtered_df['Rating'].mean()
        rating_display = f"{avg_rating:.2f}/5" if not pd.isna(avg_rating) else "N/A"
        st.metric("⭐ Average Rating", rating_display)
    
    with col3:
        high_risk_count = len(filtered_df[filtered_df['Risk_Category'] == 'High'])
        st.metric("🚨 High Risk Orders", f"{high_risk_count:,}")
    
    with col4:
        on_time_rate = (filtered_df['Delivery_Status'] == 'On-Time').mean() * 100
        st.metric("🎯 On-Time Delivery", f"{on_time_rate:.1f}%")
    
    # Main content tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Executive Dashboard", 
        "⚠️ Risk Analysis", 
        "💬 Customer Insights", 
        "🎯 Action Center"
    ])
    
    with tab1:
        executive_dashboard(filtered_df)
    
    with tab2:
        risk_analysis(filtered_df)
    
    with tab3:
        customer_insights(filtered_df)
    
    with tab4:
        action_center(filtered_df)

def executive_dashboard(df):
    """Executive dashboard with key insights"""
    st.header("📊 Executive Dashboard")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Customer satisfaction trends
        if 'Rating' in df.columns and df['Rating'].notna().sum() > 0:
            daily_ratings = df.groupby(df['Order_Date'].dt.date)['Rating'].mean().reset_index()
            fig = px.line(daily_ratings, x='Order_Date', y='Rating', 
                         title='📈 Customer Satisfaction Trends',
                         labels={'Rating': 'Average Rating', 'Order_Date': 'Date'})
            fig.update_layout(yaxis=dict(range=[1, 5]))
            st.plotly_chart(fig, use_container_width=True)
        
    with col2:
        # Delivery performance overview
        delivery_status_counts = df['Delivery_Status'].value_counts()
        colors = ['#2ed573', '#ff6348', '#ff4757']  # Green, Orange, Red
        fig = px.pie(values=delivery_status_counts.values, 
                    names=delivery_status_counts.index,
                    title='🚚 Delivery Performance Distribution',
                    color_discrete_sequence=colors)
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(
            font=dict(size=12),
            showlegend=True,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig, use_container_width=True)
    
    col3, col4 = st.columns(2)
    
    with col3:
        # Risk distribution
        risk_counts = df['Risk_Category'].value_counts()
        colors_map = {'High': '#ff4757', 'Medium': '#ffa502', 'Low': '#2ed573'}
        fig = px.bar(x=risk_counts.index, y=risk_counts.values,
                    title='⚠️ Customer Risk Distribution',
                    color=risk_counts.index,
                    color_discrete_map=colors_map)
        fig.update_layout(
            xaxis_title="Risk Level",
            yaxis_title="Number of Orders",
            showlegend=False
        )
        fig.update_traces(texttemplate='%{y}', textposition='outside')
        st.plotly_chart(fig, use_container_width=True)
    
    with col4:
        # Cost vs Revenue analysis
        df['Profit_Margin'] = ((df['Order_Value_INR'] - df['Total_Cost']) / df['Order_Value_INR'] * 100)
        avg_margin_by_segment = df.groupby('Customer_Segment')['Profit_Margin'].mean().reset_index()
        colors = ['#3742fa', '#2f3542', '#57606f']
        fig = px.bar(avg_margin_by_segment, x='Customer_Segment', y='Profit_Margin',
                    title='💰 Profit Margin by Customer Segment',
                    color='Customer_Segment',
                    color_discrete_sequence=colors)
        fig.update_layout(
            xaxis_title="Customer Segment",
            yaxis_title="Profit Margin (%)",
            showlegend=False
        )
        fig.update_traces(texttemplate='%{y:.1f}%', textposition='outside')
        st.plotly_chart(fig, use_container_width=True)

def risk_analysis(df):
    """Risk analysis dashboard"""
    st.header("⚠️ Customer Risk Analysis")
    
    # High-risk orders summary
    high_risk_orders = df[df['Risk_Category'] == 'High'].copy()
    
    if len(high_risk_orders) > 0:
        st.error(f"🚨 **{len(high_risk_orders)} High Risk Orders** require immediate attention!")
        
        # Risk score distribution
        col1, col2 = st.columns(2)
        
        with col1:
            fig = px.histogram(df, x='Customer_Risk_Score', nbins=20,
                             title='📊 Risk Score Distribution',
                             color='Risk_Category',
                             color_discrete_map={'High': '#ff4757', 'Medium': '#ffa502', 'Low': '#2ed573'})
            fig.update_layout(
                xaxis_title="Risk Score",
                yaxis_title="Number of Orders",
                bargap=0.1
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Risk by product category
            risk_by_category = df.groupby(['Product_Category', 'Risk_Category']).size().unstack(fill_value=0)
            fig = px.bar(risk_by_category, 
                        title='📦 Risk Distribution by Product Category',
                        color_discrete_map={'High': '#ff4757', 'Medium': '#ffa502', 'Low': '#2ed573'})
            fig.update_layout(
                xaxis_title="Product Category",
                yaxis_title="Number of Orders",
                legend_title="Risk Level"
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Top high-risk orders table
        st.subheader("🎯 Top High-Risk Orders")
        risk_display = high_risk_orders[['Order_ID', 'Customer_Segment', 'Product_Category', 
                                       'Rating', 'Delivery_Status', 'Customer_Risk_Score']].sort_values('Customer_Risk_Score', ascending=False).head(10)
        st.dataframe(risk_display, use_container_width=True)
        
    else:
        st.success("🎉 Excellent! No high-risk orders found in the current selection.")

def customer_insights(df):
    """Customer feedback and sentiment analysis"""
    st.header("💬 Customer Insights & Feedback")
    
    feedback_df = df[df['Has_Feedback']].copy()
    
    if len(feedback_df) > 0:
        col1, col2 = st.columns(2)
        
        with col1:
            # Rating distribution
            rating_counts = feedback_df['Rating'].value_counts().sort_index()
            colors = ['#ff4757', '#ffa502', '#ff6348', '#2ed573', '#1dd1a1']  # Red to Green gradient
            fig = px.bar(x=rating_counts.index, y=rating_counts.values,
                        title='⭐ Rating Distribution',
                        labels={'x': 'Rating', 'y': 'Count'},
                        color=rating_counts.index,
                        color_discrete_sequence=colors)
            fig.update_layout(
                xaxis_title="Rating (1-5 Stars)",
                yaxis_title="Number of Reviews",
                showlegend=False
            )
            fig.update_traces(texttemplate='%{y}', textposition='outside')
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Sentiment analysis
            if 'Sentiment' in feedback_df.columns:
                sentiment_counts = feedback_df['Sentiment'].value_counts()
                colors = ['#2ed573', '#ffa502', '#ff4757']  # Positive, Neutral, Negative
                fig = px.pie(values=sentiment_counts.values, names=sentiment_counts.index,
                           title='😊 Feedback Sentiment Analysis',
                           color_discrete_sequence=colors)
                fig.update_traces(textposition='inside', textinfo='percent+label')
                fig.update_layout(
                    showlegend=True,
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                )
                st.plotly_chart(fig, use_container_width=True)
        
        # Issue categories
        if 'Issue_Category' in feedback_df.columns:
            issue_counts = feedback_df['Issue_Category'].value_counts()
            fig = px.bar(x=issue_counts.values, y=issue_counts.index, orientation='h',
                        title='🔍 Most Common Issue Categories')
            st.plotly_chart(fig, use_container_width=True)
        
        # Word cloud
        if 'Feedback_Text' in feedback_df.columns:
            st.subheader("☁️ Customer Feedback Word Cloud")
            feedback_text = ' '.join(feedback_df['Feedback_Text'].dropna().astype(str))
            if feedback_text.strip():
                try:
                    wordcloud = WordCloud(width=800, height=400, 
                                        background_color='white',
                                        colormap='viridis').generate(feedback_text)
                    fig, ax = plt.subplots(figsize=(10, 5))
                    ax.imshow(wordcloud, interpolation='bilinear')
                    ax.axis('off')
                    st.pyplot(fig)
                except Exception as e:
                    st.warning("Could not generate word cloud. Please ensure feedback text is available.")
    else:
        st.info("📝 No customer feedback data available for the current selection.")

def action_center(df):
    """Action center with recommendations"""
    st.header("🎯 Action Center & Recommendations")
    
    # High-risk customer actions
    high_risk_orders = df[df['Risk_Category'] == 'High'].head(5)
    
    if len(high_risk_orders) > 0:
        st.subheader("🚨 Immediate Action Required")
        
        for _, order in high_risk_orders.iterrows():
            with st.expander(f"🔴 Order {order['Order_ID']} - Risk Score: {order['Customer_Risk_Score']:.0f}"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("**📋 Order Details:**")
                    st.write(f"• Customer: {order['Customer_Segment']}")
                    st.write(f"• Product: {order['Product_Category']}")
                    st.write(f"• Value: ₹{order['Order_Value_INR']:.2f}")
                    st.write(f"• Priority: {order['Priority']}")
                
                with col2:
                    st.markdown("**🎯 Recommended Actions:**")
                    
                    if order['Rating'] <= 2:
                        st.write("• 📞 **Immediate customer call**")
                        st.write("• 🎁 **Offer compensation/discount**")
                    
                    if order['Delivery_Delay_Days'] > 0:
                        st.write("• 🚚 **Priority shipping for next order**")
                        st.write("• 📧 **Proactive delivery updates**")
                    
                    if order['Has_Quality_Issue']:
                        st.write("• 🔍 **Quality control review**")
                        st.write("• 📦 **Enhanced packaging**")
                    
                    if order['Would_Recommend'] == 'No':
                        st.write("• 💼 **Assign account manager**")
                        st.write("• 📋 **Service recovery plan**")
    
    # Strategic recommendations
    st.subheader("📈 Strategic Improvement Areas")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🎯 Customer Retention Strategy")
        
        if 'Would_Recommend' in df.columns:
            churn_risk = len(df[df['Would_Recommend'] == 'No']) / len(df[df['Would_Recommend'].notna()]) * 100
            st.metric("🚨 Potential Churn Risk", f"{churn_risk:.1f}%")
        
        st.markdown("""
        **Priority Actions:**
        - 🏆 Implement loyalty rewards program
        - 📊 Regular satisfaction surveys
        - 🎁 Personalized service offerings
        - 📞 Proactive customer outreach
        """)
    
    with col2:
        st.markdown("### 🚀 Operational Excellence")
        
        delay_rate = (df['Is_Delayed']).mean() * 100
        st.metric("⏰ Current Delay Rate", f"{delay_rate:.1f}%")
        
        st.markdown("""
        **Improvement Areas:**
        - 🤖 Predictive delivery analytics
        - 📈 Real-time carrier monitoring
        - 🗺️ Route optimization algorithms
        - 📱 Customer communication automation
        """)
    
    # Export functionality
    st.subheader("📤 Export Data & Reports")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📊 Download Risk Report", type="primary"):
            risk_data = df[df['Risk_Category'] == 'High'][['Order_ID', 'Customer_Segment', 'Customer_Risk_Score', 'Rating']].to_csv(index=False)
            st.download_button(
                label="⬇️ Download CSV",
                data=risk_data,
                file_name="high_risk_customers.csv",
                mime="text/csv"
            )
    
    with col2:
        if st.button("📈 Download Performance Data"):
            perf_data = df.groupby(['Customer_Segment', 'Product_Category']).agg({
                'Rating': 'mean',
                'Customer_Risk_Score': 'mean',
                'Order_Value_INR': 'sum'
            }).to_csv()
            st.download_button(
                label="⬇️ Download CSV",
                data=perf_data,
                file_name="performance_report.csv",
                mime="text/csv"
            )
    
    with col3:
        if st.button("🗂️ Download Complete Dataset"):
            complete_data = df.to_csv(index=False)
            st.download_button(
                label="⬇️ Download CSV",
                data=complete_data,
                file_name="complete_analysis.csv",
                mime="text/csv"
            )

if __name__ == "__main__":
    main()