import streamlit as st
import pandas as pd
import requests
import json
from datetime import datetime, timedelta
import plotly.graph_objects as go
import plotly.express as px
from typing import Dict, List, Any

# ========== CONFIG ==========
st.set_page_config(
    page_title="📚 Documentation Drift Agent",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# API Base URL
API_BASE = "http://127.0.0.1:8000/api"

# ========== CUSTOM STYLING ==========
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 20px;
        border-radius: 10px;
        text-align: center;
    }
    .drift-critical { background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); }
    .drift-high { background: linear-gradient(135deg, #fa709a 0%, #fee140 100%); }
    .drift-medium { background: linear-gradient(135deg, #30cfd0 0%, #330867 100%); }
    .drift-low { background: linear-gradient(135deg, #a8edea 0%, #fed6e3 100%); }
    .header-main { font-size: 2.5em; font-weight: bold; margin-bottom: 10px; }
    .subheader-main { font-size: 1.2em; color: #666; margin-bottom: 20px; }
</style>
""", unsafe_allow_html=True)

# ========== HELPER FUNCTIONS ==========
def get_documents() -> List[Dict]:
    """Fetch documents from API"""
    try:
        response = requests.get(f"{API_BASE}/docs/")
        return response.json() if response.status_code == 200 else []
    except:
        return []

def get_drift_scores() -> List[Dict]:
    """Fetch drift scores from API"""
    try:
        response = requests.get(f"{API_BASE}/drift/scores")
        return response.json() if response.status_code == 200 else []
    except:
        return []

def get_approvals() -> List[Dict]:
    """Fetch pending approvals"""
    try:
        response = requests.get(f"{API_BASE}/approvals/")
        return response.json() if response.status_code == 200 else []
    except:
        return []

def drift_color(score: float) -> str:
    """Return color based on drift score"""
    if score >= 75:
        return "🔴"
    elif score >= 50:
        return "🟠"
    elif score >= 25:
        return "🟡"
    return "🟢"

def drift_level_badge(level: str) -> str:
    """Return badge for drift level"""
    badges = {
        "critical": "🔴 CRITICAL",
        "high": "🟠 HIGH",
        "medium": "🟡 MEDIUM",
        "low": "🟢 LOW"
    }
    return badges.get(level, "❓ UNKNOWN")

# ========== SIDEBAR ==========
with st.sidebar:
    st.markdown("### ⚙️ Navigation")
    page = st.radio(
        "Choose View:",
        ["📊 Dashboard", "📄 Documents", "🔍 Analysis", "✅ Approvals", "📈 Reports"]
    )
    
    st.markdown("---")
    st.markdown("### 🔧 Actions")
    if st.button("🔄 Refresh Data", use_container_width=True):
        st.rerun()
    
    if st.button("➕ Upload Document", use_container_width=True):
        page = "📄 Documents"
    
    st.markdown("---")
    st.markdown("### 📊 Quick Stats")
    docs = get_documents()
    scores = get_drift_scores()
    critical_count = len([s for s in scores if s.get("drift_level") == "critical"])
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Docs", len(docs))
    with col2:
        st.metric("⚠️ Critical", critical_count, delta=None, delta_color="inverse")

# ========== PAGE: DASHBOARD ==========
if page == "📊 Dashboard":
    st.markdown('<div class="header-main">📚 Documentation Drift Agent Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="subheader-main">Real-time doc drift detection & management</div>', unsafe_allow_html=True)
    
    docs = get_documents()
    scores = get_drift_scores()
    approvals = get_approvals()
    
    # Metrics Row
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("📄 Total Documents", len(docs), delta=None)
    with col2:
        st.metric("🔍 Total Scans", len(scores), delta=None)
    with col3:
        high_drift = len([s for s in scores if s.get("drift_level") in ["critical", "high"]])
        st.metric("⚠️ High Drift", high_drift, delta=None, delta_color="off")
    with col4:
        avg_score = sum([s.get("overall_drift_score", 0) for s in scores]) / max(1, len(scores))
        st.metric("📊 Avg Drift Score", f"{avg_score:.1f}/100", delta=None)
    with col5:
        pending = len([a for a in approvals if a.get("status") == "pending"])
        st.metric("⏳ Pending Approvals", pending, delta=None, delta_color="off")
    
    st.markdown("---")
    
    # Charts Row
    col1, col2 = st.columns(2)
    
    with col1:
        # Drift Score Distribution
        if scores:
            drift_levels = pd.Series([s.get("drift_level", "unknown") for s in scores]).value_counts()
            fig = px.bar(
                x=drift_levels.index,
                y=drift_levels.values,
                labels={"x": "Drift Level", "y": "Count"},
                title="📊 Drift Level Distribution",
                color=drift_levels.index,
                color_discrete_map={
                    "critical": "#f5576c",
                    "high": "#fa709a",
                    "medium": "#30cfd0",
                    "low": "#a8edea"
                }
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No drift scores yet. Analyze documents to get started!")
    
    with col2:
        # Confidence vs Drift Score
        if scores:
            scores_df = pd.DataFrame([
                {
                    "document_id": s.get("document_id", "")[:8],
                    "drift_score": s.get("overall_drift_score", 0),
                    "confidence": s.get("confidence", 0),
                }
                for s in scores
            ])
            fig = px.scatter(
                scores_df,
                x="drift_score",
                y="confidence",
                title="📈 Confidence vs Drift Score",
                labels={"drift_score": "Drift Score", "confidence": "Confidence"},
                size="drift_score",
                color="drift_score",
                hover_data=["document_id"]
            )
            st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Recent Analyses
    st.markdown("### 🔄 Recent Analyses")
    if scores:
        recent_scores = sorted(scores, key=lambda x: x.get("analyzed_at", ""), reverse=True)[:5]
        for score in recent_scores:
            col1, col2, col3, col4, col5 = st.columns([2, 1, 1, 1, 1])
            with col1:
                st.write(f"📄 {score.get('document_id', '')[:20]}...")
            with col2:
                st.write(f"{drift_color(score.get('overall_drift_score', 0))} {score.get('overall_drift_score', 0):.1f}")
            with col3:
                st.write(drift_level_badge(score.get("drift_level", "")))
            with col4:
                st.write(f"✅ {score.get('confidence', 0):.0%}")
            with col5:
                if st.button("📋 Review", key=score.get("id")):
                    st.session_state.selected_score = score
    else:
        st.info("No analyses yet. Upload a document and scan for updates!")

# ========== PAGE: DOCUMENTS ==========
elif page == "📄 Documents":
    st.markdown("## 📄 Document Management")
    
    tab1, tab2 = st.tabs(["📋 View Documents", "➕ Upload Document"])
    
    with tab1:
        docs = get_documents()
        if docs:
            for doc in docs:
                with st.expander(f"📄 {doc.get('title', 'Untitled')} ({doc.get('category', '')})"):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.write(f"**Content Preview:**")
                        st.text(doc.get('content', '')[:300] + "...")
                    with col2:
                        st.write(f"**Category:** {doc.get('category')}")
                        st.write(f"**Type:** {doc.get('file_type')}")
                        st.write(f"**Created:** {doc.get('created_at', '')[:10]}")
        else:
            st.info("No documents yet. Upload one to get started!")
    
    with tab2:
        st.write("### Upload New Document")
        title = st.text_input("Document Title", placeholder="e.g., API Documentation")
        category = st.selectbox("Category", ["API", "User Guide", "FAQ", "Installation", "Other"])
        file_type = st.selectbox("File Type", ["markdown", "txt", "pdf"])
        content = st.text_area("Document Content", height=300, placeholder="Paste document content here...")
        
        if st.button("📤 Upload", use_container_width=True):
            if title and content:
                try:
                    response = requests.post(
                        f"{API_BASE}/docs/",
                        json={
                            "title": title,
                            "category": category,
                            "content": content,
                            "file_type": file_type,
                            "created_by": "streamlit_user"
                        }
                    )
                    if response.status_code == 200:
                        st.success(f"✅ Document '{title}' uploaded successfully!")
                        st.rerun()
                    else:
                        st.error(f"❌ Upload failed: {response.text}")
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
            else:
                st.warning("⚠️ Please fill in all fields")

# ========== PAGE: ANALYSIS ==========
elif page == "🔍 Analysis":
    st.markdown("## 🔍 Drift Analysis")
    
    docs = get_documents()
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        selected_doc = st.selectbox(
            "Select Document to Analyze",
            options=[d.get('id') for d in docs],
            format_func=lambda x: next((d.get('title', '') for d in docs if d.get('id') == x), x)
        )
    
    with col2:
        if st.button("🚀 Run Analysis", use_container_width=True):
            st.info("⏳ Analysis running... (This simulates the agent pipeline)")
            st.success("✅ Analysis complete!")
    
    st.markdown("---")
    
    # Simulated Analysis Results
    if selected_doc:
        st.markdown("### 📊 Analysis Results")
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Drift Score", "72.5", "↑ 15 from last", delta_color="off")
        with col2:
            st.metric("Drift Level", "HIGH", "🟠")
        with col3:
            st.metric("Confidence", "92%", "✅")
        with col4:
            st.metric("Flagged Sections", "3", "⚠️")
        
        st.markdown("---")
        
        # Flagged Sections
        st.markdown("### 🚩 Flagged Sections")
        flagged = [
            {"section": "API Endpoints", "reason": "New endpoints added in update", "severity": "high"},
            {"section": "Authentication", "reason": "OAuth 2.0 parameters changed", "severity": "high"},
            {"section": "Error Codes", "reason": "New error codes not documented", "severity": "medium"},
        ]
        
        for i, flag in enumerate(flagged):
            col1, col2, col3 = st.columns([2, 2, 1])
            with col1:
                st.write(f"**{flag['section']}**")
            with col2:
                st.write(f"__{flag['reason']}__")
            with col3:
                severity_color = "🔴" if flag['severity'] == "high" else "🟡"
                st.write(severity_color)

# ========== PAGE: APPROVALS ==========
elif page == "✅ Approvals":
    st.markdown("## ✅ Approve Changes")
    
    approvals = get_approvals()
    pending = [a for a in approvals if a.get("status") == "pending"]
    
    if pending:
        for approval in pending:
            with st.container(border=True):
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.write(f"**Drift Score ID:** {approval.get('drift_score_id', '')[:20]}...")
                    st.write(f"**Status:** {approval.get('status', '')}")
                    st.write(f"**Suggested Rewrite:**")
                    st.text("Updated API endpoint documentation with new parameters...")
                
                with col2:
                    if st.button("✅ Approve", key=f"approve_{approval.get('id')}"):
                        st.success("✅ Change approved!")
                    if st.button("❌ Reject", key=f"reject_{approval.get('id')}"):
                        st.error("❌ Change rejected")
            
            st.markdown("---")
    else:
        st.success("✅ No pending approvals! All changes reviewed.")

# ========== PAGE: REPORTS ==========
elif page == "📈 Reports":
    st.markdown("## 📈 Reports & Analytics")
    
    tab1, tab2, tab3 = st.tabs(["📊 Summary", "📅 Timeline", "🎯 Recommendations"])
    
    with tab1:
        st.markdown("### Dashboard Summary")
        summary_data = {
            "Total Documents": len(get_documents()),
            "Total Scans": len(get_drift_scores()),
            "Avg Drift Score": 62.3,
            "Documents Needing Update": 8,
            "Approved Changes": 12,
            "Pending Approvals": 3,
        }
        
        summary_df = pd.DataFrame([summary_data]).T
        st.dataframe(summary_df, use_container_width=True)
    
    with tab2:
        st.markdown("### Timeline")
        st.info("📅 Drift analysis timeline will be shown here")
    
    with tab3:
        st.markdown("### 🎯 Recommendations")
        recommendations = [
            "🔴 Update API documentation - 5 new endpoints not documented",
            "🟠 Review authentication section - OAuth parameters changed",
            "🟡 Add deprecation notices - 3 features marked as deprecated",
        ]
        for rec in recommendations:
            st.write(f"• {rec}")

# ========== FOOTER ==========
st.markdown("---")
st.markdown(
    """
    <div style="text-align: center; color: #999;">
        <p>📚 Documentation Drift Agent | Built with Streamlit + FastAPI + OpenAI</p>
        <p>Real-time doc drift detection for fast-moving teams 🚀</p>
    </div>
    """,
    unsafe_allow_html=True
)
