"""
Main Streamlit Dashboard for Wikipedia Analysis System
Real-time monitoring and analysis interface
"""

import streamlit as st
from pymongo import MongoClient
from datetime import datetime, timedelta
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from config.database_config import DatabaseConfig
from data_ingestion.wikipedia_client import WikipediaClient
from data_ingestion.stream_processor import StreamProcessor
import time

# Page configuration
st.set_page_config(
    page_title="Wikipedia Analysis System",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .alert-critical {
        background-color: #ffebee;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #f44336;
    }
    .alert-high {
        background-color: #fff3e0;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #ff9800;
    }
    .alert-moderate {
        background-color: #fff9c4;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #fbc02d;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
if 'db_client' not in st.session_state:
    try:
        st.session_state.db_client = MongoClient(DatabaseConfig.MONGODB_URI)
        st.session_state.db = st.session_state.db_client[DatabaseConfig.DATABASE_NAME]
        st.session_state.connected = True
    except:
        st.session_state.connected = False

if 'stream_processor' not in st.session_state:
    st.session_state.stream_processor = StreamProcessor(st.session_state.db_client if st.session_state.connected else None)

if 'wiki_client' not in st.session_state:
    st.session_state.wiki_client = WikipediaClient()

# Sidebar navigation
st.sidebar.title("📚 Wikipedia Analysis")
page = st.sidebar.radio(
    "Navigation",
    ["🏠 Dashboard", "🚨 Vandalism Detection", "⚔️ Edit Wars", 
     "👥 Contributor Reputation", "📊 Anomaly Detection", "📥 Data Collection"]
)

# Helper functions
def get_recent_edits(limit=100):
    """Get recent edits from database"""
    if not st.session_state.connected:
        return []
    return list(st.session_state.db.edits.find().sort("timestamp", -1).limit(limit))

def get_alerts(alert_type=None, status="OPEN", limit=50):
    """Get alerts from database"""
    if not st.session_state.connected:
        return []
    query = {"status": status}
    if alert_type:
        query["alert_type"] = alert_type
    return list(st.session_state.db.alerts.find(query).sort("timestamp", -1).limit(limit))

def get_users(sort_by="reputation_score", limit=20):
    """Get users from database"""
    if not st.session_state.connected:
        return []
    return list(st.session_state.db.users.find().sort(sort_by, -1).limit(limit))

# Page: Dashboard
if page == "🏠 Dashboard":
    st.markdown('<p class="main-header">📚 Wikipedia Analysis System</p>', unsafe_allow_html=True)
    
    # Connection status
    if st.session_state.connected:
        st.success("✅ Connected to MongoDB")
    else:
        st.error("❌ Not connected to MongoDB. Run `python mongodb_setup.py` first.")
        st.stop()
    
    # Metrics row
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_edits = st.session_state.db.edits.count_documents({})
        st.metric("Total Edits", f"{total_edits:,}")
    
    with col2:
        open_alerts = st.session_state.db.alerts.count_documents({"status": "OPEN"})
        st.metric("Open Alerts", open_alerts, delta="Active")
    
    with col3:
        total_users = st.session_state.db.users.count_documents({})
        st.metric("Users Tracked", f"{total_users:,}")
    
    with col4:
        edit_wars = st.session_state.db.alerts.count_documents({"alert_type": "EDIT_WAR", "status": "OPEN"})
        st.metric("Active Edit Wars", edit_wars)
    
    st.divider()
    
    # Recent activity
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🚨 Recent Alerts")
        alerts = get_alerts(limit=10)
        
        if alerts:
            for alert in alerts:
                severity = alert.get('severity', 'LOW')
                alert_type = alert.get('alert_type', 'UNKNOWN')
                page_title = alert.get('page_title', 'Unknown')
                timestamp = alert.get('timestamp', datetime.now())
                
                css_class = f"alert-{severity.lower()}" if severity.lower() in ['critical', 'high', 'moderate'] else 'metric-card'
                
                st.markdown(f"""
                    <div class="{css_class}">
                        <strong>{alert_type}</strong> - {severity}<br>
                        <small>Page: {page_title}</small><br>
                        <small>{timestamp.strftime('%Y-%m-%d %H:%M:%S')}</small>
                    </div>
                """, unsafe_allow_html=True)
                st.write("")
        else:
            st.info("No recent alerts")
    
    with col2:
        st.subheader("📝 Recent Edits")
        edits = get_recent_edits(limit=10)
        
        if edits:
            for edit in edits:
                user = edit.get('user', {}).get('name', 'Unknown')
                page_title = edit.get('page_title', 'Unknown')
                vandalism_score = edit.get('vandalism_score', 0)
                timestamp = edit.get('timestamp', datetime.now())
                
                color = "🔴" if vandalism_score >= 70 else "🟡" if vandalism_score >= 50 else "🟢"
                
                st.markdown(f"""
                    <div class="metric-card">
                        {color} <strong>{user}</strong> edited <em>{page_title}</em><br>
                        <small>Risk: {vandalism_score}/100 | {timestamp.strftime('%Y-%m-%d %H:%M:%S')}</small>
                    </div>
                """, unsafe_allow_html=True)
                st.write("")
        else:
            st.info("No recent edits")
    
    st.divider()
    
    # Charts
    st.subheader("📊 System Analytics")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Alert distribution
        alert_counts = st.session_state.db.alerts.aggregate([
            {"$group": {"_id": "$alert_type", "count": {"$sum": 1}}}
        ])
        alert_data = list(alert_counts)
        
        if alert_data:
            fig = px.pie(
                values=[x['count'] for x in alert_data],
                names=[x['_id'] for x in alert_data],
                title="Alert Distribution"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No alert data available")
    
    with col2:
        # Severity distribution
        severity_counts = st.session_state.db.alerts.aggregate([
            {"$group": {"_id": "$severity", "count": {"$sum": 1}}}
        ])
        severity_data = list(severity_counts)
        
        if severity_data:
            fig = px.bar(
                x=[x['_id'] for x in severity_data],
                y=[x['count'] for x in severity_data],
                title="Alert Severity Levels",
                labels={'x': 'Severity', 'y': 'Count'}
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No severity data available")

# Page: Vandalism Detection
elif page == "🚨 Vandalism Detection":
    st.title("🚨 Vandalism Detection")
    st.write("Real-time vandalism detection using **Bloom Filter** algorithm")
    
    tab1, tab2, tab3 = st.tabs(["📊 Overview", "🧪 Test Detection", "📋 Reports"])
    
    with tab1:
        st.subheader("Bloom Filter Statistics")
        
        vandalism_detector = st.session_state.stream_processor.vandalism_detector
        bloom_stats = vandalism_detector.bloom_filter.get_stats()
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Known Vandals", bloom_stats['items_added'])
            st.metric("Bit Array Size", f"{bloom_stats['bit_array_size']:,}")
        
        with col2:
            st.metric("Hash Functions", bloom_stats['hash_count'])
            st.metric("Bits Set", f"{bloom_stats['bits_set']:,}")
        
        with col3:
            st.metric("Fill Ratio", f"{bloom_stats['fill_ratio']*100:.2f}%")
            st.metric("False Positive Rate", f"{bloom_stats['current_false_positive_rate']*100:.4f}%")
        
        st.divider()
        
        # Recent vandalism alerts
        st.subheader("🚨 Recent Vandalism Alerts")
        vandalism_alerts = get_alerts(alert_type="VANDALISM", limit=20)
        
        if vandalism_alerts:
            df_alerts = pd.DataFrame([{
                'Severity': a.get('severity'),
                'Page': a.get('page_title'),
                'User': a.get('user'),
                'Score': a.get('details', {}).get('vandalism_score', 0),
                'Action': a.get('details', {}).get('recommended_action', 'N/A'),
                'Time': a.get('timestamp', datetime.now()).strftime('%Y-%m-%d %H:%M')
            } for a in vandalism_alerts])
            
            st.dataframe(df_alerts, use_container_width=True)
        else:
            st.info("No vandalism alerts found")
    
    with tab2:
        st.subheader("🧪 Test Vandalism Detection")
        st.write("Enter edit details to test the vandalism detection system")
        
        with st.form("vandalism_test"):
            col1, col2 = st.columns(2)
            
            with col1:
                username = st.text_input("Username", "TestUser123")
                is_anonymous = st.checkbox("Anonymous User (IP)")
                page_title = st.text_input("Page Title", "Test Page")
            
            with col2:
                bytes_changed = st.number_input("Bytes Changed", value=0, min_value=-5000, max_value=5000)
                comment = st.text_area("Edit Comment", "Test edit")
                is_revert = st.checkbox("Is Revert")
            
            submitted = st.form_submit_button("🔍 Analyze Edit")
            
            if submitted:
                test_edit = {
                    'user': {
                        'name': username,
                        'id': 0 if is_anonymous else 12345,
                        'is_anonymous': is_anonymous,
                        'is_bot': False
                    },
                    'page_title': page_title,
                    'bytes_changed': bytes_changed,
                    'comment': comment,
                    'edit_type': 'revert' if is_revert else 'major'
                }
                
                result = vandalism_detector.calculate_risk_score(test_edit)
                
                st.divider()
                st.subheader("📊 Analysis Results")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Vandalism Score", f"{result['vandalism_score']}/100")
                
                with col2:
                    severity_color = {"CRITICAL": "🔴", "HIGH": "🟠", "MODERATE": "🟡", "LOW": "🟢"}
                    st.metric("Severity", f"{severity_color.get(result['severity'], '⚪')} {result['severity']}")
                
                with col3:
                    st.metric("Recommended Action", result['action'])
                
                st.write("**Risk Factors Detected:**")
                for factor in result['risk_factors']:
                    st.write(f"- {factor}")
    
    with tab3:
        st.subheader("📋 Vandalism Reports")
        
        # Add vandal to blacklist
        with st.expander("➕ Add Vandal to Blacklist"):
            with st.form("add_vandal"):
                vandal_username = st.text_input("Username")
                vandal_reason = st.text_area("Reason")
                
                if st.form_submit_button("Add to Blacklist"):
                    vandalism_detector.add_vandal(vandal_username, vandal_reason)
                    st.success(f"✅ Added {vandal_username} to blacklist")
        
        # Statistics
        stats = vandalism_detector.get_statistics()
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Total Vandalism Alerts", stats.get('total_alerts', 0))
        with col2:
            st.metric("Open Alerts", stats.get('open_alerts', 0))

# Page: Edit Wars
elif page == "⚔️ Edit Wars":
    st.title("⚔️ Edit War Detection")
    st.write("Detect edit wars using **DGIM Algorithm** for sliding window analysis")
    
    tab1, tab2 = st.tabs(["📊 Active Edit Wars", "📈 DGIM Analysis"])
    
    with tab1:
        st.subheader("🔥 Active Edit Wars")
        
        edit_war_detector = st.session_state.stream_processor.edit_war_detector
        active_wars = edit_war_detector.get_active_edit_wars()
        
        if active_wars:
            for war in active_wars:
                page_id = war.get('page_id')
                severity = war.get('severity')
                revert_count = war.get('revert_count')
                recommendation = war.get('recommendation')
                
                css_class = f"alert-{severity.lower()}"
                
                st.markdown(f"""
                    <div class="{css_class}">
                        <h4>Page ID: {page_id}</h4>
                        <strong>Severity:</strong> {severity}<br>
                        <strong>Revert Count:</strong> {revert_count}<br>
                        <strong>Recommendation:</strong> {recommendation}
                    </div>
                """, unsafe_allow_html=True)
                st.write("")
        else:
            st.success("✅ No active edit wars detected")
        
        st.divider()
        
        # Statistics
        stats = edit_war_detector.get_statistics()
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Pages Tracked", stats['total_pages_tracked'])
        with col2:
            st.metric("Active Wars", stats['active_edit_wars'])
        with col3:
            st.metric("Critical", stats['critical_wars'], delta="Urgent" if stats['critical_wars'] > 0 else None)
        with col4:
            st.metric("High", stats['high_wars'])
    
    with tab2:
        st.subheader("📈 DGIM Algorithm Analysis")
        
        st.write("**Algorithm Properties:**")
        col1, col2 = st.columns(2)
        
        with col1:
            st.info("""
            **Space Complexity:** O(log² W)
            - W = window size
            - Extremely memory efficient
            """)
        
        with col2:
            st.info("""
            **Time Complexity:** O(log W) per update
            - Fast real-time processing
            - Maintains approximation guarantee
            """)
        
        # Page-specific analysis
        st.subheader("🔍 Page-Specific Analysis")
        
        page_id = st.number_input("Enter Page ID", min_value=1, value=1001)
        
        if st.button("Analyze Page"):
            page_history = edit_war_detector.get_page_history(page_id)
            
            if 'error' not in page_history:
                st.json(page_history)
            else:
                st.warning(page_history['error'])

# Page: Contributor Reputation
elif page == "👥 Contributor Reputation":
    st.title("👥 Contributor Reputation System")
    st.write("Multi-component reputation scoring using **Flajolet-Martin Algorithm**")
    
    tab1, tab2, tab3 = st.tabs(["🏆 Leaderboard", "🔍 User Lookup", "📊 Tier Distribution"])
    
    with tab1:
        st.subheader("🏆 Top Contributors")
        
        reputation_system = st.session_state.stream_processor.reputation_system
        leaderboard = reputation_system.get_leaderboard(limit=20)
        
        if leaderboard:
            df_leaderboard = pd.DataFrame([{
                'Rank': idx + 1,
                'User ID': user['user_id'],
                'Score': user['reputation_score'],
                'Tier': user['reputation_tier'],
                'Total Edits': user['statistics']['total_edits'],
                'Unique Pages': user['statistics']['unique_pages_estimate'],
                'Trusted': '✅' if user['is_trusted'] else '❌'
            } for idx, user in enumerate(leaderboard)])
            
            st.dataframe(df_leaderboard, use_container_width=True)
        else:
            st.info("No reputation data available")
    
    with tab2:
        st.subheader("🔍 User Reputation Lookup")
        
        user_id = st.number_input("Enter User ID", min_value=1, value=5001)
        
        if st.button("Look Up User"):
            reputation = reputation_system.calculate_reputation(user_id)
            
            if reputation['reputation_score'] > 0:
                st.markdown(f"### User #{user_id}")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Reputation Score", f"{reputation['reputation_score']}/100")
                with col2:
                    st.metric("Tier", reputation['reputation_tier'])
                with col3:
                    st.metric("Trusted", "✅ Yes" if reputation['is_trusted'] else "❌ No")
                
                st.divider()
                
                st.subheader("📊 Component Breakdown")
                
                components = reputation['components']
                fig = go.Figure(data=[
                    go.Bar(
                        x=list(components.keys()),
                        y=list(components.values()),
                        text=[f"{v:.1f}" for v in components.values()],
                        textposition='auto'
                    )
                ])
                fig.update_layout(
                    title="Reputation Components",
                    xaxis_title="Component",
                    yaxis_title="Score"
                )
                st.plotly_chart(fig, use_container_width=True)
                
                st.subheader("📈 Statistics")
                stats = reputation['statistics']
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.metric("Total Edits", stats['total_edits'])
                    st.metric("Reverted Edits", stats['reverted_edits'])
                with col2:
                    st.metric("Unique Pages (FM Estimate)", stats['unique_pages_estimate'])
                    st.metric("Account Age", f"{stats['account_age_days']} days")
                
                st.write("**Top Categories:**")
                for cat, count in stats['top_categories']:
                    st.write(f"- {cat}: {count} edits")
            else:
                st.warning("No data found for this user")
    
    with tab3:
        st.subheader("📊 Reputation Tier Distribution")
        
        stats = reputation_system.get_statistics()
        tier_dist = stats.get('tier_distribution', {})
        
        if tier_dist:
            fig = px.pie(
                values=list(tier_dist.values()),
                names=list(tier_dist.keys()),
                title="User Distribution by Tier"
            )
            st.plotly_chart(fig, use_container_width=True)
            
            st.write("**Tier Definitions:**")
            for tier, (min_score, max_score) in DatabaseConfig.REPUTATION_TIERS.items():
                st.write(f"- **{tier}**: {min_score}-{max_score} points")
        else:
            st.info("No tier distribution data available")

# Page: Anomaly Detection
elif page == "📊 Anomaly Detection":
    st.title("📊 Anomaly Detection")
    st.write("Statistical anomaly detection using **Z-Score Analysis**")
    
    tab1, tab2 = st.tabs(["🚨 Active Anomalies", "📈 Z-Score Analysis"])
    
    with tab1:
        st.subheader("🚨 Active Anomalies")
        
        anomaly_alerts = get_alerts(alert_type="ANOMALY", limit=20)
        
        if anomaly_alerts:
            for alert in anomaly_alerts:
                severity = alert.get('severity', 'LOW')
                page_title = alert.get('page_title', 'Unknown')
                details = alert.get('details', {})
                z_score = details.get('z_score', 0)
                
                css_class = f"alert-{severity.lower()}"
                
                st.markdown(f"""
                    <div class="{css_class}">
                        <h4>{page_title}</h4>
                        <strong>Severity:</strong> {severity}<br>
                        <strong>Z-Score:</strong> {z_score:.2f}<br>
                        <strong>Baseline Mean:</strong> {details.get('baseline_mean', 0):.2f}<br>
                        <strong>Baseline Std:</strong> {details.get('baseline_std', 0):.2f}
                    </div>
                """, unsafe_allow_html=True)
                st.write("")
        else:
            st.success("✅ No anomalies detected")
    
    with tab2:
        st.subheader("📈 Z-Score Analysis")
        
        st.write("**Z-Score Thresholds:**")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.info("**Moderate:** |z| > 3.0")
        with col2:
            st.warning("**High:** |z| > 5.0")
        with col3:
            st.error("**Critical:** |z| > 10.0")
        
        st.write("""
        The Z-Score algorithm detects unusual edit activity by comparing current 
        activity levels against historical baselines using statistical analysis.
        
        **Formula:** z = (x - μ) / σ
        - x = current value
        - μ = baseline mean
        - σ = baseline standard deviation
        """)

# Page: Data Collection
elif page == "📥 Data Collection":
    st.title("📥 Data Collection")
    st.write("Collect and process Wikipedia edits in real-time or batch mode")
    
    tab1, tab2 = st.tabs(["🔄 Manual Collection", "📊 Collection Stats"])
    
    with tab1:
        st.subheader("🔄 Collect Wikipedia Edits")
        
        col1, col2 = st.columns(2)
        
        with col1:
            mode = st.radio("Data Source", ["Mock Data (Testing)", "Live Wikipedia API"])
            count = st.number_input("Number of Edits", min_value=10, max_value=500, value=50)
        
        with col2:
            st.info("""
            **Mock Data:** Generate synthetic edits for testing
            
            **Live API:** Fetch real edits from Wikipedia
            (Rate limited to 500 edits per request)
            """)
        
        if st.button("🚀 Start Collection", type="primary"):
            use_mock = mode == "Mock Data (Testing)"
            
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            wiki_client = st.session_state.wiki_client
            stream_processor = st.session_state.stream_processor
            
            status_text.text("Collecting edits...")
            
            if use_mock:
                edits = [wiki_client.generate_mock_edit() for _ in range(count)]
            else:
                raw_changes = wiki_client.fetch_recent_changes(limit=count)
                edits = [wiki_client.parse_edit_data(change) for change in raw_changes]
            
            progress_bar.progress(50)
            status_text.text(f"Processing {len(edits)} edits...")
            
            results = stream_processor.process_batch(edits)
            
            progress_bar.progress(100)
            status_text.text("✅ Collection completed!")
            
            st.success(f"Successfully processed {len(results)} edits")
            
            # Display summary
            vandalism_count = sum(1 for r in results if r['analyses']['vandalism']['is_vandalism'])
            edit_wars = sum(1 for r in results if r['analyses']['edit_war']['is_edit_war'])
            anomalies = sum(1 for r in results if r['analyses']['anomaly']['is_anomaly'])
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Vandalism Detected", vandalism_count)
            with col2:
                st.metric("Edit Wars", edit_wars)
            with col3:
                st.metric("Anomalies", anomalies)
    
    with tab2:
        st.subheader("📊 Processing Statistics")
        
        stats = st.session_state.stream_processor.get_statistics()
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Processed", stats['total_edits_processed'])
            st.metric("Vandalism Detected", stats['vandalism_detected'])
        
        with col2:
            st.metric("Edit Wars", stats['edit_wars_detected'])
            st.metric("Anomalies", stats['anomalies_detected'])
        
        with col3:
            st.metric("Processing Rate", f"{stats['edits_per_second']:.2f} edits/sec")
            st.metric("Runtime", f"{stats['runtime_seconds']:.1f} sec")
        
        if st.button("🔄 Reset Statistics"):
            st.session_state.stream_processor.reset_statistics()
            st.success("Statistics reset!")
            st.rerun()

# Footer
st.divider()
st.markdown("""
    <div style='text-align: center; color: gray;'>
        <small>Wikipedia Analysis System | Big Data Streaming Algorithms | 
        Bloom Filter • DGIM • Flajolet-Martin • Z-Score</small>
    </div>
""", unsafe_allow_html=True)
