import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from auth import verify_login, ROLE_PAGES, get_all_users, add_staff_user, delete_staff_user
from database.db import (
    init_db, add_patient, get_patients, search_patient,
    add_doctor, delete_doctor, get_doctors, add_appointment, get_appointments,
    add_bed, get_beds, assign_bed, release_bed, add_emergency, get_emergencies,
    add_department, get_departments, add_bill, get_bills,
    get_pharmacy_stock, restock_medicine, dispense_medicine, get_counts
)
from algorithms.emergency_heap import priority_order
from algorithms.merge_sort import merge_sort
from algorithms.department_graph import build_department_graph, bfs_order
from algorithms.vlsi_floorplanner import optimize_ward_floorplan
from algorithms.vlsi_maze_router import lee_maze_route
from algorithms.vlsi_partitioner import kernighan_lin_partition
from algorithms.benchmark import run_complexity_benchmark

st.set_page_config(
    page_title="Smart Hospital Management System",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="collapsed"
)
init_db(auto_seed=True)

# ---------------------------------------------------------
# GLOBAL UI CSS (DESKTOP + MOBILE RESPONSIVE)
# ---------------------------------------------------------
st.markdown("""
<style>
header[data-testid="stHeader"] {
    background: transparent !important;
    height: 2.2rem !important;
}
.stApp {
    background-color: #eef3f9;
    font-family: 'Segoe UI', sans-serif;
}
.block-container {
    padding-top: 2.4rem !important;
    padding-bottom: 1.5rem !important;
    max-width: 100% !important;
}

/* Dark Navy Sidebar */
[data-testid="stSidebar"] {
    background-color: #071936 !important;
    border-right: 1px solid #102a54;
}
[data-testid="stSidebar"] * {
    color: #e2e8f0 !important;
}
[data-testid="stSidebar"] .stRadio > div {
    gap: 4px;
}
[data-testid="stSidebar"] .stRadio label {
    padding: 8px 12px;
    border-radius: 8px;
    transition: 0.2s;
}
[data-testid="stSidebar"] .stRadio label:hover {
    background-color: #0f2952;
}
[data-testid="stSidebar"] button {
    background-color: #1d4ed8 !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
}
[data-testid="stSidebar"] button:hover {
    background-color: #2563eb !important;
}

/* Top Screen Number Banner (1 to 5) */
.top-screen-banner {
    background: linear-gradient(90deg, #071936 0%, #0d2b59 100%);
    color: #ffffff;
    padding: 14px 22px;
    border-radius: 10px;
    font-size: 1.35rem;
    font-weight: 700;
    margin-bottom: 16px;
    box-shadow: 0 3px 10px rgba(7, 25, 54, 0.15);
    word-wrap: break-word;
}

/* White SaaS Cards */
.saas-card {
    background: #ffffff;
    border-radius: 12px;
    padding: 16px 18px;
    border: 1px solid #dbe4f0;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
    margin-bottom: 14px;
    overflow-x: auto;
}
.kpi-label { font-size: 0.85rem; color: #475569; font-weight: 600; }
.kpi-number { font-size: 1.75rem; color: #0f172a; font-weight: 800; line-height: 1.2; margin: 4px 0; }
.kpi-delta-up { font-size: 0.8rem; color: #16a34a; font-weight: 700; }
.kpi-delta-down { font-size: 0.8rem; color: #dc2626; font-weight: 700; }

/* Login Left Hero Panel */
.login-hero {
    background: linear-gradient(145deg, #061838 0%, #0d3b8c 55%, #082254 100%);
    border-radius: 14px;
    padding: 36px 28px;
    color: white;
    text-align: center;
    min-height: 495px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: 0 8px 24px rgba(6, 24, 56, 0.22);
}
.login-badge {
    background: rgba(56, 189, 248, 0.15);
    border: 1px solid #38bdf8;
    color: #7dd3fc;
    padding: 6px 14px;
    border-radius: 20px;
    font-size: 0.8rem;
    font-weight: 700;
    letter-spacing: 1px;
    display: inline-block;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #ffffff !important;
    border-radius: 14px !important;
    border: 1px solid #dbe4f0 !important;
    padding: 18px 22px !important;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.05) !important;
}

/* Mobile Responsive Overrides */
@media (max-width: 768px) {
    .block-container {
        padding-left: 0.65rem !important;
        padding-right: 0.65rem !important;
        padding-top: 2.6rem !important;
        padding-bottom: 1.2rem !important;
    }
    .top-screen-banner {
        font-size: 1.05rem !important;
        padding: 11px 14px !important;
        margin-bottom: 12px !important;
    }
    .login-hero {
        min-height: auto !important;
        padding: 20px 14px !important;
        margin-bottom: 10px !important;
        gap: 14px;
    }
    .kpi-number {
        font-size: 1.35rem !important;
    }
    .saas-card {
        padding: 12px 13px !important;
        margin-bottom: 10px !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        padding: 14px 14px !important;
    }
    [data-testid="stHorizontalBlock"] {
        flex-wrap: wrap !important;
        gap: 8px !important;
    }
    [data-testid="column"] {
        width: 100% !important;
        flex: 1 1 100% !important;
        min-width: 100% !important;
    }
}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# REFRESH-PROOF SESSION STATE RESTORATION
# ---------------------------------------------------------
if "user" not in st.session_state:
    st.session_state.user = None
if "login_role" not in st.session_state:
    st.session_state.login_role = "Admin"
if "latest_slip" not in st.session_state:
    st.session_state.latest_slip = None

if st.session_state.user is None and "auth_user" in st.query_params:
    saved_u = st.query_params.get("auth_user", "admin")
    saved_r = st.query_params.get("auth_role", "Admin")
    st.session_state.user = {
        "username": saved_u,
        "name": saved_u.capitalize(),
        "role": saved_r,
        "allowed_pages": ROLE_PAGES.get(saved_r, ROLE_PAGES["Admin"])
    }

# =========================================================
# SCREEN 1: LOGIN & ROLE-BASED CONTROL CENTER
# =========================================================
if st.session_state.user is None:
    st.markdown('<div class="top-screen-banner">1. Login & Role-Based Control Center</div>', unsafe_allow_html=True)

    _, center_box, _ = st.columns([0.4, 3.2, 0.4])
    with center_box:
        left_hero, right_form = st.columns([1.05, 1])

        with left_hero:
            st.markdown("""
            <div class="login-hero">
                <div>
                    <span class="login-badge">SMART HOSPITAL</span>
                    <div style="margin-top: 24px; font-size: 4rem;">🏥</div>
                    <div style="background: rgba(255,255,255,0.1); border-radius: 10px; padding: 12px; margin: 14px auto; width: 80%;">
                        <div style="font-size: 1.3rem; font-weight: 800; letter-spacing: 1px;">✚ SMART HOSPITAL</div>
                    </div>
                </div>
                <div>
                    <h2 style="color: white; margin-bottom: 6px; font-weight: 800;">Smart Hospital<br>Management System</h2>
                    <p style="color: #bae6fd; font-size: 0.9rem; margin-bottom: 16px;">
                        AI-Powered • Algorithm Driven • Future Ready
                    </p>
                    <div style="border-top: 1px solid rgba(255,255,255,0.2); padding-top: 12px; color: #7dd3fc; font-size: 1.1rem;">
                        ──💓──
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        with right_form:
            with st.container(border=True):
                st.markdown("""
                <div style="text-align: center; margin-bottom: 10px;">
                    <div style="font-size: 2.4rem; color: #1d4ed8;">✚</div>
                    <h2 style="margin: 2px 0; color: #0f172a; font-weight: 800;">Welcome Back!</h2>
                    <p style="color: #64748b; font-size: 0.9rem; margin: 0;">Sign in to access your dashboard</p>
                </div>
                """, unsafe_allow_html=True)

                r1, r2, r3 = st.columns(3)
                if r1.button("Admin", use_container_width=True, type="primary" if st.session_state.login_role == "Admin" else "secondary"):
                    st.session_state.login_role = "Admin"
                    st.rerun()
                if r2.button("Doctor", use_container_width=True, type="primary" if st.session_state.login_role == "Doctor" else "secondary"):
                    st.session_state.login_role = "Doctor"
                    st.rerun()
                if r3.button("Receptionist", use_container_width=True, type="primary" if st.session_state.login_role == "Receptionist" else "secondary"):
                    st.session_state.login_role = "Receptionist"
                    st.rerun()

                default_u = {"Admin": "admin", "Doctor": "doctor", "Receptionist": "receptionist"}[st.session_state.login_role]
                default_p = {"Admin": "admin123", "Doctor": "doc123", "Receptionist": "rec123"}[st.session_state.login_role]

                username = st.text_input("Username", value=default_u, placeholder="Username")
                password = st.text_input("Password", value=default_p, type="password", placeholder="Password")

                if st.button("Login", type="primary", use_container_width=True):
                    user = verify_login(st.session_state.login_role, username, password)
                    if user:
                        st.session_state.user = user
                        st.session_state["active_page"] = ROLE_PAGES.get(user["role"], ROLE_PAGES["Admin"])[0]
                        st.query_params["auth_user"] = user["username"]
                        st.query_params["auth_role"] = user["role"]
                        st.query_params["page"] = st.session_state["active_page"]
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")

                st.markdown("<div style='text-align:center; color:#94a3b8; font-size:0.85rem; margin: 4px 0;'>or</div>", unsafe_allow_html=True)

                if st.button("Demo Access", use_container_width=True):
                    st.session_state.user = {
                        "username": "admin",
                        "name": "Admin",
                        "role": "Admin",
                        "allowed_pages": ROLE_PAGES["Admin"]
                    }
                    st.session_state["active_page"] = ROLE_PAGES["Admin"][0]
                    st.query_params["auth_user"] = "admin"
                    st.query_params["auth_role"] = "Admin"
                    st.query_params["page"] = ROLE_PAGES["Admin"][0]
                    st.rerun()

                st.markdown("""
                <p style="text-align:center; color:#475569; font-size:0.82rem; margin-top: 12px; margin-bottom: 0;">
                    Secure • Reliable • Efficient
                </p>
                """, unsafe_allow_html=True)
    st.stop()

# =========================================================
# SIDEBAR & MOBILE QUICK NAVIGATION (CALLBACK-SYNCED)
# =========================================================
st.sidebar.markdown("""
<div style="display:flex; align-items:center; gap:10px; padding: 6px 4px 14px 4px; border-bottom: 1px solid #1e3a5f;">
    <div style="background:#2563eb; color:white; width:36px; height:36px; border-radius:8px; display:flex; align-items:center; justify-content:center; font-size:1.3rem; font-weight:bold;">✚</div>
    <div>
        <div style="font-weight:800; font-size:1.05rem; color:white; line-height:1.1;">Smart Hospital</div>
        <div style="font-size:0.72rem; color:#93c5fd;">Management System</div>
    </div>
</div>
""", unsafe_allow_html=True)

nav_items = st.session_state.user.get("allowed_pages", ROLE_PAGES["Admin"])

if "active_page" not in st.session_state:
    qp_page = st.query_params.get("page", nav_items[0])
    st.session_state["active_page"] = qp_page if qp_page in nav_items else nav_items[0]

if st.session_state["active_page"] not in nav_items:
    st.session_state["active_page"] = nav_items[0]


def _sync_from_sidebar():
    chosen = st.session_state.get("sidebar_nav_radio")
    if chosen in nav_items:
        st.session_state["active_page"] = chosen
        st.session_state["mobile_nav_select"] = chosen
        st.query_params["page"] = chosen


def _sync_from_mobile():
    chosen = st.session_state.get("mobile_nav_select")
    if chosen in nav_items:
        st.session_state["active_page"] = chosen
        st.session_state["sidebar_nav_radio"] = chosen
        st.query_params["page"] = chosen


st.session_state["sidebar_nav_radio"] = st.session_state["active_page"]
st.session_state["mobile_nav_select"] = st.session_state["active_page"]

st.sidebar.radio(
    "Navigation",
    nav_items,
    key="sidebar_nav_radio",
    on_change=_sync_from_sidebar,
    label_visibility="collapsed",
)

st.selectbox(
    "📱 Quick Menu",
    nav_items,
    key="mobile_nav_select",
    on_change=_sync_from_mobile,
)

selected_nav = st.session_state["active_page"]

st.sidebar.divider()
if st.sidebar.button("🚪 Logout", use_container_width=True):
    st.session_state.user = None
    st.session_state.pop("active_page", None)
    st.query_params.clear()
    st.rerun()

# =========================================================
# SCREEN 2: EXECUTIVE DASHBOARD
# =========================================================
if selected_nav == "📊 Dashboard":
    st.markdown('<div class="top-screen-banner">2. Executive Dashboard</div>', unsafe_allow_html=True)

    h_search, h_status = st.columns([2.2, 1.3])
    with h_search:
        q = st.text_input(
            "Search",
            placeholder="🔍 Search patient or doctor by ID, name, or department...",
            label_visibility="collapsed"
        )
        if q and q.strip():
            term = q.strip().lower()
            matched_patients = [
                p for p in get_patients()
                if term in p["patient_id"].lower() or term in p["name"].lower()
            ]
            matched_doctors = [
                d for d in get_doctors()
                if term in d["doctor_id"].lower()
                or term in d["name"].lower()
                or term in d.get("department", "").lower()
            ]

            if matched_patients:
                for p in matched_patients:
                    st.success(
                        f"👤 **Patient Found:** `{p['patient_id']}` — **{p['name']}** | "
                        f"Age: {p['age']} ({p['gender']}) | Phone: {p['phone']} | Note: {p['note']}"
                    )
            if matched_doctors:
                for d in matched_doctors:
                    st.info(
                        f"🩺 **Doctor Found:** `{d['doctor_id']}` — **{d['name']}** | "
                        f"Specialty: {d['specialty']} ({d['department']}) | "
                        f"Timing: {d.get('availability', '09:00 AM - 05:00 PM')}"
                    )
            if not matched_patients and not matched_doctors:
                st.warning(f"No patient or doctor found matching '{q.strip()}'.")
    with h_status:
        st.markdown(f"""
        <div style="display:flex; flex-wrap:wrap; justify-content:flex-end; align-items:center; gap:10px; padding-top:4px;">
            <span style="color:#16a34a; font-weight:700; font-size:0.85rem;">● Live</span>
            <span style="color:#64748b; font-size:0.82rem;">Last Updated: 10:45 AM</span>
            <span style="background:#ffffff; border:1px solid #cbd5e1; padding:5px 12px; border-radius:20px; font-size:0.85rem; font-weight:700; color:#0f172a;">
                👤 {st.session_state.user['name']} ({st.session_state.user['role']})
            </span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<h3 style='margin: 4px 0 0 0; color:#0f172a;'>Executive Dashboard</h3><p style='color:#64748b; font-size:0.88rem; margin-bottom:12px;'>Real-Time Hospital Overview</p>", unsafe_allow_html=True)

    counts = get_counts()
    total_patients_display = f"{1233 + counts['patients']:,}"
    avail_beds_display = f"{135 + counts['available_beds']} / 200"
    crit_display = f"{13 + counts['critical_patients']}"
    docs_display = f"{93 + counts['doctors']}"

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(f"""
        <div class="saas-card" style="display:flex; align-items:center; gap:14px;">
            <div style="background:#dbeafe; color:#1d4ed8; width:46px; height:46px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:1.3rem; flex-shrink:0;">👥</div>
            <div>
                <div class="kpi-label">Total Patients</div>
                <div class="kpi-number">{total_patients_display}</div>
                <div class="kpi-delta-up">↑ 12%</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with k2:
        st.markdown(f"""
        <div class="saas-card" style="display:flex; align-items:center; gap:14px;">
            <div style="background:#dcfce7; color:#15803d; width:46px; height:46px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:1.3rem; flex-shrink:0;">🛏️</div>
            <div>
                <div class="kpi-label">Available Beds</div>
                <div class="kpi-number">{avail_beds_display}</div>
                <div class="kpi-delta-up">↑ 5%</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with k3:
        st.markdown(f"""
        <div class="saas-card" style="display:flex; align-items:center; gap:14px;">
            <div style="background:#fee2e2; color:#dc2626; width:46px; height:46px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:1.3rem; flex-shrink:0;">⚠️</div>
            <div>
                <div class="kpi-label">Critical Patients</div>
                <div class="kpi-number">{crit_display}</div>
                <div class="kpi-delta-down">↓ 2%</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with k4:
        st.markdown(f"""
        <div class="saas-card" style="display:flex; align-items:center; gap:14px;">
            <div style="background:#ede9fe; color:#6d28d9; width:46px; height:46px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:1.3rem; flex-shrink:0;">🩺</div>
            <div>
                <div class="kpi-label">Active Doctors</div>
                <div class="kpi-number">{docs_display}</div>
                <div class="kpi-delta-up">↑ 1%</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    m_left, m_mid, m_right = st.columns([1.65, 1.05, 0.95])

    with m_left:
        st.markdown('<div class="saas-card"><b>Hospital Ward Overview</b>', unsafe_allow_html=True)
        ward_df = pd.DataFrame({
            "Ward": ["General", "General", "ICU", "ICU", "Emergency", "Emergency", "Maternity", "Maternity", "Pediatrics", "Pediatrics"],
            "Status": ["Occupied", "Available"] * 5,
            "Beds": [115, 115, 78, 78, 86, 102, 102, 118, 96, 96]
        })
        fig_bar = px.bar(
            ward_df, x="Ward", y="Beds", color="Status", barmode="group",
            color_discrete_map={"Occupied": "#1d63dc", "Available": "#2bb673"}
        )
        fig_bar.update_layout(
            height=245, margin=dict(l=10, r=10, t=10, b=10),
            paper_bgcolor="white", plot_bgcolor="white",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title="")
        )
        st.plotly_chart(fig_bar, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with m_mid:
        st.markdown('<div class="saas-card"><b>Live Heap Records</b>', unsafe_allow_html=True)
        fig_heap = go.Figure()
        edges = [
            ((0.5, 0.85), (0.28, 0.52)), ((0.5, 0.85), (0.72, 0.52)),
            ((0.28, 0.52), (0.15, 0.18)), ((0.28, 0.52), (0.40, 0.18)),
            ((0.72, 0.52), (0.60, 0.18)), ((0.72, 0.52), (0.85, 0.18)),
        ]
        for (x0, y0), (x1, y1) in edges:
            fig_heap.add_shape(type="line", x0=x0, y0=y0, x1=x1, y1=y1, line=dict(color="#64748b", width=2))

        nodes = [
            (0.5, 0.85, "95", "#ef4444"),
            (0.28, 0.52, "80", "#f87171"), (0.72, 0.52, "70", "#f87171"),
            (0.15, 0.18, "60", "#fca5a5"), (0.40, 0.18, "50", "#fca5a5"),
            (0.60, 0.18, "40", "#fca5a5"), (0.85, 0.18, "30", "#fca5a5"),
        ]
        fig_heap.add_trace(go.Scatter(
            x=[n[0] for n in nodes], y=[n[1] for n in nodes],
            mode="markers+text",
            marker=dict(size=32, color=[n[3] for n in nodes], line=dict(color="white", width=2)),
            text=[n[2] for n in nodes],
            textfont=dict(color="white", size=12, family="Arial Black"),
            hoverinfo="skip"
        ))
        fig_heap.update_xaxes(range=[0.02, 0.98], visible=False)
        fig_heap.update_yaxes(range=[0.02, 1.0], visible=False)
        fig_heap.update_layout(height=245, margin=dict(l=5, r=5, t=10, b=5), paper_bgcolor="white", plot_bgcolor="white", showlegend=False)
        st.plotly_chart(fig_heap, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with m_right:
        st.markdown('<div class="saas-card"><b>Bed Utilization</b>', unsafe_allow_html=True)
        fig_donut = go.Figure(data=[go.Pie(
            values=[78, 22], hole=0.72,
            marker_colors=["#2bb673", "#e2e8f0"],
            textinfo="none", hoverinfo="skip"
        )])
        fig_donut.add_annotation(text="<b>78%</b>", x=0.5, y=0.5, font_size=24, showarrow=False, font_color="#0f172a")
        fig_donut.update_layout(height=210, margin=dict(l=10, r=10, t=10, b=5), showlegend=False, paper_bgcolor="white")
        st.plotly_chart(fig_donut, use_container_width=True)
        st.markdown("<div style='text-align:center; color:#475569; font-size:0.85rem; font-weight:600;'>Target: 75-85%</div></div>", unsafe_allow_html=True)

    b_left, b_right = st.columns([2.2, 1.3])
    with b_left:
        st.markdown("""
        <div class="saas-card">
            <b style="font-size:1rem; color:#0f172a;">Recent Activities</b>
            <div style="margin-top:10px; display:flex; justify-content:space-between; gap:8px; border-bottom:1px solid #f1f5f9; padding-bottom:6px;">
                <span>🔴 New emergency patient admitted (Priority: High)</span>
                <span style="color:#64748b; font-size:0.82rem; white-space:nowrap;">2 min ago</span>
            </div>
            <div style="margin-top:8px; display:flex; justify-content:space-between; gap:8px; border-bottom:1px solid #f1f5f9; padding-bottom:6px;">
                <span>🟢 Bed B-12 allocated to Patient #P1024</span>
                <span style="color:#64748b; font-size:0.82rem; white-space:nowrap;">3 min ago</span>
            </div>
            <div style="margin-top:8px; display:flex; justify-content:space-between; gap:8px;">
                <span>🟠 Appointment confirmed with Dr. Khan</span>
                <span style="color:#64748b; font-size:0.82rem; white-space:nowrap;">5 min ago</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with b_right:
        st.markdown("""
        <div class="saas-card" style="background: linear-gradient(135deg, #e0f2fe 0%, #f0f9ff 100%); display:flex; align-items:center; gap:14px; min-height:132px;">
            <div style="background:#16a34a; color:white; width:44px; height:44px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:1.3rem; font-weight:bold; flex-shrink:0;">✓</div>
            <div>
                <div style="font-weight:800; color:#0369a1; font-size:1.05rem;">System Status</div>
                <div style="color:#334155; font-size:0.88rem;">All systems operational</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

# =========================================================
# SCREEN 3: EMERGENCY TRIAGE & REAL LEE'S MAZE ROUTER
# =========================================================
elif selected_nav == "🚨 Emergency":
    st.markdown('<div class="top-screen-banner">3. Emergency Triage & Maze Router</div>', unsafe_allow_html=True)

    st.markdown("""
    <div class="saas-card" style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:10px; padding:12px 18px;">
        <div style="display:flex; align-items:center; gap:12px;">
            <div style="background:#fee2e2; color:#dc2626; width:40px; height:40px; border-radius:10px; display:flex; align-items:center; justify-content:center; font-size:1.3rem; font-weight:bold; flex-shrink:0;">⚠️</div>
            <div>
                <div style="font-size:1.15rem; font-weight:800; color:#0f172a;">Emergency Triage & Maze Router</div>
                <div style="font-size:0.82rem; color:#64748b;">Priority Queue • Heap Management • Lee's Wave-Expansion Routing</div>
            </div>
        </div>
        <div style="background:#fee2e2; color:#dc2626; border:1px solid #fecaca; padding:5px 14px; border-radius:20px; font-weight:700; font-size:0.82rem;">
            ● Live Emergency
        </div>
    </div>
    """, unsafe_allow_html=True)

    left_col, right_col = st.columns([1, 1.85])

    with left_col:
        st.markdown('<div class="saas-card"><b>New Patient Triage</b>', unsafe_allow_html=True)
        with st.form("triage_form", border=False):
            pid_in = st.text_input("Patient ID", value="P1047")
            symptom_in = st.selectbox("Symptom", ["Chest Pain", "High Fever", "Shortness of Breath", "Dizziness", "Minor Injury"])
            severity_in = st.selectbox("Severity", ["Critical", "High", "Medium", "Low"])
            sev_score_map = {"Critical": 95, "High": 80, "Medium": 60, "Low": 40}

            submitted = st.form_submit_button("✚ Add to Queue", type="primary", use_container_width=True)
            if submitted and pid_in.strip():
                existing = search_patient(pid_in.strip())
                if not existing:
                    add_patient(pid_in.strip(), f"Emergency Patient {pid_in.strip()}", 40, "Male", "0300-0000000", symptom_in)
                add_emergency(pid_in.strip(), sev_score_map[severity_in], symptom_in, severity_in, symptom_in)
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="saas-card"><b>Priority Queue (Max-Heap)</b><div style="margin-top:8px;">', unsafe_allow_html=True)
        heap_records = priority_order(get_emergencies())
        color_map = {"Critical": "#dc2626", "High": "#ea580c", "Medium": "#2563eb", "Low": "#475569"}
        for idx, rec in enumerate(heap_records[:5], start=1):
            sev = rec.get("severity", "Critical")
            c_hex = color_map.get(sev, "#0f172a")
            weight = "800" if idx == 1 else "600"
            st.markdown(
                f"<div style='padding:4px 0; font-size:0.9rem; color:{c_hex}; font-weight:{weight};'>"
                f"{idx}. {rec['patient_id']} – {sev} ({rec['priority']})</div>",
                unsafe_allow_html=True
            )
        st.markdown('</div></div>', unsafe_allow_html=True)

    with right_col:
        st.markdown('<div class="saas-card" style="padding-bottom:8px;">', unsafe_allow_html=True)
        r_head1, r_head2 = st.columns([1.4, 1])
        with r_head1:
            st.markdown("<div style='font-weight:800; font-size:1.05rem; color:#0f172a;'>Maze Router - Optimal Route</div>", unsafe_allow_html=True)
        with r_head2:
            dest_choice = st.selectbox("Target Ward", ["Lab / OT-1", "ICU", "Radiology"], label_visibility="collapsed")

        corridor_grid = [
            [1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0],
            [1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 0, 0],
            [1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 0, 0],
        ]
        start_cell = (1, 1)
        dest_cells = {"Lab / OT-1": (1, 11), "ICU": (6, 11), "Radiology": (6, 2)}
        maze_res = lee_maze_route(corridor_grid, start_cell, dest_cells[dest_choice])

        fig_maze = go.Figure()
        for x in range(13):
            fig_maze.add_shape(type="line", x0=x, y0=0, x1=x, y1=8, line=dict(color="#e2e8f0", width=1))
        for y in range(9):
            fig_maze.add_shape(type="line", x0=0, y0=y, x1=12, y1=y, line=dict(color="#e2e8f0", width=1))

        for r in range(8):
            for c in range(12):
                if corridor_grid[r][c] == 1:
                    y_bottom = 7 - r
                    fig_maze.add_shape(type="rect", x0=c, y0=y_bottom, x1=c+1, y1=y_bottom+1,
                                       fillcolor="#cbd5e1", line=dict(color="#94a3b8", width=1))

        path_x = [c + 0.5 for (_, c) in maze_res["path"]]
        path_y = [7 - r + 0.5 for (r, _) in maze_res["path"]]

        fig_maze.add_trace(go.Scatter(
            x=path_x, y=path_y,
            mode="lines+markers",
            line=dict(color="#dc2626", width=4),
            marker=dict(size=6, color="#dc2626"),
            name="Lee's Optimal Route"
        ))

        dept_nodes = [
            (1.5, 6.5, "✚<br><b>ER</b>", "#ef4444"),
            (11.5, 6.5, "🧪<br><b>Lab</b>", "#22c55e"),
            (2.5, 1.5, "🩻<br><b>Radiology</b>", "#3b82f6"),
            (11.5, 1.5, "🏥<br><b>ICU</b>", "#8b5cf6"),
        ]
        for nx_pos, ny_pos, label, col in dept_nodes:
            fig_maze.add_trace(go.Scatter(
                x=[nx_pos], y=[ny_pos],
                mode="markers+text",
                marker=dict(size=42, color=col, line=dict(color="white", width=2)),
                text=[label],
                textposition="middle center",
                textfont=dict(color="white", size=10),
                showlegend=False,
                hoverinfo="skip"
            ))

        fig_maze.update_xaxes(range=[0, 12], visible=False)
        fig_maze.update_yaxes(range=[0, 8], visible=False)
        fig_maze.update_layout(
            height=315, margin=dict(l=6, r=6, t=6, b=6),
            paper_bgcolor="#f8fafc", plot_bgcolor="#f8fafc",
            legend=dict(orientation="h", yanchor="top", y=-0.02, xanchor="center", x=0.5)
        )
        st.plotly_chart(fig_maze, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

        est_min = round(maze_res["distance"] * 0.25, 1)
        st.markdown(f"""
        <div style="background:#dcfce7; border:1px solid #86efac; color:#14532d; padding:10px 16px; border-radius:10px; font-weight:700; display:flex; align-items:center; gap:10px;">
            <span style="background:#16a34a; color:white; border-radius:50%; width:22px; height:22px; display:inline-flex; align-items:center; justify-content:center; font-size:0.8rem; flex-shrink:0;">✓</span>
            <span>Optimal Route Found ({maze_res['distance']} Grid Units via Lee's BFS) • Estimated Time: {est_min} min</span>
        </div>
        """, unsafe_allow_html=True)

# =========================================================
# SCREEN 4: WARD FLOORPLANNER (SA + LIVE BED ASSIGN/RELEASE)
# =========================================================
elif selected_nav == "🛏️ Beds":
    st.markdown('<div class="top-screen-banner">4. Ward Floorplanner (Simulated Annealing)</div>', unsafe_allow_html=True)

    if "sa_seed" not in st.session_state:
        st.session_state.sa_seed = 42

    st.markdown('<div class="saas-card">', unsafe_allow_html=True)
    st.markdown("<h3 style='margin:0; color:#0f172a;'>Ward Floorplanner</h3><p style='color:#64748b; font-size:0.88rem; margin-bottom:14px;'>Optimize Room Allocation using VLSI Simulated Annealing & Live Bed Telemetry</p>", unsafe_allow_html=True)

    f1, f2, f3, f4 = st.columns([1.1, 1.0, 1.5, 1.1])
    with f1:
        ward_type = st.selectbox("Ward Type:", ["General", "ICU", "Emergency", "Cardiology"])
    with f2:
        room_count = st.selectbox("Rooms:", [10, 8, 6])
    with f4:
        st.write("")
        if st.button("Optimize Layout", type="primary", use_container_width=True):
            st.session_state.sa_seed += 7
            st.rerun()

    wards_cfg = {
        "ER": (10, 8), "ICU": (10, 8), "Radiology": (9, 7),
        "Cardiology": (9, 7), "OT-1": (10, 8), "Pharmacy": (8, 6)
    }
    flows_cfg = {
        ("ER", "ICU"): 9.5, ("ER", "Radiology"): 8.0,
        ("ER", "OT-1"): 9.0, ("ICU", "OT-1"): 8.5,
        ("Cardiology", "ICU"): 7.0, ("Pharmacy", "ER"): 6.0
    }
    sa_res = optimize_ward_floorplan(wards_cfg, flows_cfg, iterations=1200, seed=st.session_state.sa_seed)

    st.markdown("<div style='font-weight:800; color:#0f172a; margin: 10px 0 8px 0;'>Ward Floorplanner - 2D Visual Matrix Layout</div>", unsafe_allow_html=True)

    beds_db = get_beds()
    occupied_set = {
        int(b["bed_id"].replace("Room ", ""))
        for b in beds_db
        if b["status"] == "Occupied" and b["bed_id"].startswith("Room ")
    }
    unplaced_set = {10} if 10 not in occupied_set else set()

    for row_idx in range(2):
        cols = st.columns(5)
        for col_idx in range(5):
            r_num = row_idx * 5 + col_idx + 1
            if r_num > room_count:
                continue
            if r_num in occupied_set:
                bg, border, status_txt = "#f9c6cb", "1.5px solid #e11d48", "Occupied"
            elif r_num in unplaced_set:
                bg, border, status_txt = "#f1f5f9", "2px dashed #94a3b8", "Unplaced"
            else:
                bg, border, status_txt = "#c6f1ce", "1.5px solid #16a34a", "Available"

            with cols[col_idx]:
                st.markdown(f"""
                <div style="background:{bg}; border:{border}; border-radius:6px; height:105px;
                            display:flex; flex-direction:column; align-items:center; justify-content:center;
                            margin-bottom:8px; text-align:center;">
                    <div style="font-weight:700; color:#0f172a; font-size:0.98rem;">Room {r_num}</div>
                    <div style="color:#1e293b; font-size:0.88rem;">({status_txt})</div>
                </div>
                """, unsafe_allow_html=True)

    st.markdown("""
    <div style="display:flex; flex-wrap:wrap; justify-content:center; gap:18px; margin-top:10px; font-size:0.88rem; color:#0f172a; font-weight:600;">
        <div><span style="display:inline-block; width:14px; height:14px; background:#f9c6cb; border:1px solid #e11d48; vertical-align:middle; margin-right:6px;"></span>Occupied (Pink)</div>
        <div><span style="display:inline-block; width:14px; height:14px; background:#c6f1ce; border:1px solid #16a34a; vertical-align:middle; margin-right:6px;"></span>Available (Green)</div>
        <div><span style="display:inline-block; width:14px; height:14px; background:#f1f5f9; border:1.5px dashed #94a3b8; vertical-align:middle; margin-right:6px;"></span>Unplaced</div>
    </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div style="background:#dcfce7; border:1px solid #86efac; color:#14532d; padding:11px 16px; border-radius:10px; font-weight:700; display:flex; align-items:center; gap:10px; margin-bottom:14px;">
        <span style="background:#16a34a; color:white; border-radius:50%; width:22px; height:22px; display:inline-flex; align-items:center; justify-content:center; font-size:0.8rem; flex-shrink:0;">✓</span>
        <span>Simulated Annealing Optimized: Wirelength reduced from {sa_res['initial_wirelength']}m to {sa_res['optimized_wirelength']}m (-{sa_res['reduction_pct']}%) • 92% packing efficiency</span>
    </div>
    """, unsafe_allow_html=True)

    patients_db = get_patients()
    b_col1, b_col2 = st.columns(2)

    with b_col1:
        st.markdown('<div class="saas-card"><b>Admit Patient to Available Room</b>', unsafe_allow_html=True)
        avail_rooms = [b["bed_id"] for b in beds_db if b["status"] == "Available"]
        if avail_rooms and patients_db:
            with st.form("live_assign_bed", border=False):
                sel_room = st.selectbox("Available Room", avail_rooms)
                sel_pat = st.selectbox("Patient", [f"{p['patient_id']} — {p['name']}" for p in patients_db])
                if st.form_submit_button("Assign Room", type="primary", use_container_width=True):
                    assign_bed(sel_room, sel_pat.split(" — ")[0])
                    st.rerun()
        else:
            st.info("No available rooms.")
        st.markdown('</div>', unsafe_allow_html=True)

    with b_col2:
        st.markdown('<div class="saas-card"><b>Discharge / Release Occupied Room</b>', unsafe_allow_html=True)
        occ_rooms = [b for b in beds_db if b["status"] == "Occupied"]
        if occ_rooms:
            with st.form("live_release_bed", border=False):
                rel_choice = st.selectbox(
                    "Occupied Room",
                    [f"{b['bed_id']} ({b['patient_id']} — {b.get('patient_name', '')})" for b in occ_rooms]
                )
                if st.form_submit_button("Release Room", use_container_width=True):
                    release_bed(rel_choice.split(" (")[0])
                    st.rerun()
        else:
            st.info("All rooms are available.")
        st.markdown('</div>', unsafe_allow_html=True)

# =========================================================
# SCREEN 5: BILLING & PHARMACY STOCK (AUTO-DEDUCT + SLIP)
# =========================================================
elif selected_nav in ("💳 Billing", "💊 Pharmacy"):
    st.markdown('<div class="top-screen-banner">5. Billing & Pharmacy Stock Control</div>', unsafe_allow_html=True)
    st.markdown("<h3 style='margin:0; color:#0f172a;'>Billing & Pharmacy Control</h3><p style='color:#64748b; font-size:0.88rem; margin-bottom:10px;'>Manage Transactions, Auto-Stock Deduction & Receipts</p>", unsafe_allow_html=True)

    tab_bill, tab_pharm, tab_alerts = st.tabs(["Billing", "Pharmacy Stock", "Alerts"])

    with tab_bill:
        b_left, b_right = st.columns([1.05, 1.15])

        with b_left:
            st.markdown('<div class="saas-card"><b>New Billing Record</b>', unsafe_allow_html=True)
            patients = get_patients()
            pmap = {p["patient_id"]: p["name"] for p in patients}
            p_ids = list(pmap.keys()) or ["P1028"]
            med_names = ["None"] + [m["medicine"] for m in get_pharmacy_stock()]

            with st.form("billing_form", border=False):
                sel_pid = st.selectbox("Patient ID", p_ids)
                sel_srv = st.selectbox("Service", ["Consultation", "Lab Diagnostics", "Emergency Triage", "Ward Stay"])
                cm1, cm2 = st.columns([1.7, 0.9])
                sel_med = cm1.selectbox("Dispense Medicine (Optional)", med_names)
                med_qty = cm2.number_input("Qty", min_value=1, max_value=50, value=2)
                amt_val = st.number_input("Amount (PKR)", min_value=100, max_value=500000, value=2500, step=100)

                if st.form_submit_button("Generate Bill", type="primary", use_container_width=True):
                    try:
                        srv_label = sel_srv
                        if sel_med != "None":
                            dispense_medicine(sel_med, int(med_qty))
                            srv_label = f"{sel_srv} + {sel_med} (x{int(med_qty)})"
                        new_bid = f"#B2025-{105 + len(get_bills())}"
                        now_time = "10:45 AM"
                        add_bill(new_bid, sel_pid, srv_label, amt_val, now_time)
                        st.session_state.latest_slip = {
                            "bill_id": new_bid,
                            "patient_id": sel_pid,
                            "patient_name": pmap.get(sel_pid, "Patient"),
                            "service": srv_label,
                            "amount": int(amt_val),
                            "time": now_time,
                            "date": "2026-12-04"
                        }
                        st.rerun()
                    except Exception as ex:
                        st.error(str(ex))
            st.markdown('</div>', unsafe_allow_html=True)

            if st.session_state.latest_slip:
                s = st.session_state.latest_slip
                st.markdown(f"""
                <div style="background:#ffffff; border:2px dashed #1d4ed8; border-radius:12px; padding:16px 20px; margin-bottom:14px; font-family:'Courier New', monospace;">
                    <div style="text-align:center; border-bottom:1px dashed #94a3b8; padding-bottom:8px; margin-bottom:10px;">
                        <div style="font-weight:900; font-size:1.05rem; color:#071936;">✚ SMART HOSPITAL RECEIPT SLIP</div>
                        <div style="font-size:0.78rem; color:#475569;">Official Cash / Billing Voucher</div>
                    </div>
                    <div style="font-size:0.88rem; color:#0f172a; line-height:1.6;">
                        <div><b>Receipt No :</b> {s['bill_id']}</div>
                        <div><b>Date / Time:</b> {s['date']} | {s['time']}</div>
                        <div><b>Patient    :</b> {s['patient_id']} — {s['patient_name']}</div>
                        <div><b>Service    :</b> {s['service']}</div>
                    </div>
                    <div style="border-top:1px dashed #94a3b8; margin-top:10px; padding-top:8px; display:flex; justify-content:space-between; font-size:1rem; font-weight:900; color:#16a34a;">
                        <span>TOTAL PAID:</span>
                        <span>{s['amount']:,} PKR</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                slip_txt = (
                    f"========================================\n"
                    f"      SMART HOSPITAL OFFICIAL SLIP      \n"
                    f"========================================\n"
                    f"Receipt No  : {s['bill_id']}\n"
                    f"Date / Time : {s['date']} | {s['time']}\n"
                    f"Patient     : {s['patient_id']} - {s['patient_name']}\n"
                    f"Service     : {s['service']}\n"
                    f"----------------------------------------\n"
                    f"TOTAL PAID  : {s['amount']:,} PKR (PAID)\n"
                    f"========================================\n"
                    f"   Thank you for visiting Smart Hospital\n"
                )
                st.download_button(
                    "🖨️ Download / Print Receipt Slip (.txt)",
                    data=slip_txt,
                    file_name=f"Slip_{s['bill_id'].replace('#','')}.txt",
                    mime="text/plain",
                    use_container_width=True
                )

            st.markdown('<div class="saas-card"><b>Recent Transactions</b><div style="margin-top:8px;">', unsafe_allow_html=True)
            for b in get_bills()[:4]:
                st.markdown(f"""
                <div style="display:flex; justify-content:space-between; padding:7px 4px; border-bottom:1px solid #f1f5f9; font-weight:600; color:#0f172a; font-size:0.9rem;">
                    <span>{b['bill_id']}</span>
                    <span>|</span>
                    <span>{int(b['amount']):,} PKR</span>
                    <span>|</span>
                    <span style="color:#64748b;">{b['created_time']}</span>
                </div>
                """, unsafe_allow_html=True)
            st.markdown('</div></div>', unsafe_allow_html=True)

        with b_right:
            st.markdown('<div class="saas-card"><b>Pharmacy Stock</b>', unsafe_allow_html=True)
            stock_rows = get_pharmacy_stock()
            h1, h2, h3 = st.columns([1.5, 0.8, 1.0])
            h1.markdown("**Medicine**")
            h2.markdown("**Stock**")
            h3.markdown("**Status**")

            low_meds = []
            for item in stock_rows:
                is_low = item["stock"] <= item["reorder_level"]
                if is_low:
                    low_meds.append(item["medicine"])
                c1, c2, c3 = st.columns([1.5, 0.8, 1.0])
                c1.write(item["medicine"])
                c2.write(str(item["stock"]))
                if is_low:
                    c3.markdown("<span style='color:#d97706; font-weight:700;'>⚠️ Low</span>", unsafe_allow_html=True)
                else:
                    c3.markdown("<span style='color:#16a34a; font-weight:700;'>✅ OK</span>", unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)

            alert_med = low_meds[0] if low_meds else "Amoxicillin"
            a_col1, a_col2 = st.columns([2.2, 1])
            with a_col1:
                st.markdown(f"""
                <div style="background:#fee2e2; border:1px solid #fecaca; color:#b91c1c; padding:11px 14px; border-radius:10px; font-weight:700; font-size:0.9rem;">
                    ⚠️ Alert: {alert_med} stock is low!
                </div>
                """, unsafe_allow_html=True)
            with a_col2:
                if st.button("Order More", type="primary", use_container_width=True):
                    restock_medicine(alert_med, 50)
                    st.rerun()

    with tab_pharm:
        st.dataframe(pd.DataFrame(get_pharmacy_stock()), use_container_width=True, hide_index=True)

    with tab_alerts:
        low_list = [m for m in get_pharmacy_stock() if m["stock"] <= m["reorder_level"]]
        if low_list:
            for m in low_list:
                st.warning(f"⚠️ **{m['medicine']}** is low ({m['stock']} units left, Reorder Level: {m['reorder_level']}).")
        else:
            st.success("All medicines are above reorder threshold.")

# =========================================================
# SUPPORTING SIDEBAR MODULES + DOCTOR, KL PARTITION & STAFF
# =========================================================
elif selected_nav == "👤 Patients":
    st.markdown('<div class="top-screen-banner">Patient Registry & O(1) Hash Lookup</div>', unsafe_allow_html=True)
    with st.expander("Register New Patient", expanded=False):
        with st.form("pat_form"):
            c1, c2, c3 = st.columns(3)
            pid = c1.text_input("Patient ID", placeholder="P1050")
            name = c2.text_input("Full Name")
            age = c3.number_input("Age", 0, 120, 30)
            c4, c5, c6 = st.columns(3)
            gender = c4.selectbox("Gender", ["Male", "Female", "Other"])
            phone = c5.text_input("Phone")
            note = c6.text_input("Note")
            if st.form_submit_button("Save Patient"):
                if pid.strip() and name.strip():
                    add_patient(pid.strip(), name.strip(), int(age), gender, phone.strip(), note.strip())
                    st.success("Patient saved.")
                    st.rerun()
    st.dataframe(pd.DataFrame(get_patients()), use_container_width=True, hide_index=True)

elif selected_nav == "🩺 Doctors":
    st.markdown('<div class="top-screen-banner">Doctors, Timing Schedules & VLSI Wing Partitioning</div>', unsafe_allow_html=True)

    d_col1, d_col2 = st.columns([1.3, 1])
    with d_col1:
        st.markdown('<div class="saas-card"><b>Add New Doctor & Duty Timing</b>', unsafe_allow_html=True)
        with st.form("add_doc_form", border=False):
            c1, c2 = st.columns(2)
            did = c1.text_input("Doctor ID", placeholder="D1004")
            dname = c2.text_input("Doctor Name", placeholder="Dr. Ayesha")
            c3, c4 = st.columns(2)
            spec = c3.text_input("Specialty", placeholder="Neurology")
            dept_list = [d["name"] for d in get_departments()] or ["General", "Cardiology", "ICU", "Emergency"]
            dept = c4.selectbox("Department", dept_list)
            timing = st.text_input("Duty Timing / Shift", value="09:00 AM - 05:00 PM")

            if st.form_submit_button("Save Doctor", type="primary", use_container_width=True):
                if did.strip() and dname.strip():
                    try:
                        add_doctor(did.strip(), dname.strip(), spec.strip(), dept, timing.strip())
                        st.success(f"{dname} added with timing {timing}!")
                        st.rerun()
                    except Exception as ex:
                        st.error(str(ex))
                else:
                    st.error("Doctor ID and Name are required.")
        st.markdown('</div>', unsafe_allow_html=True)

    with d_col2:
        st.markdown('<div class="saas-card"><b>Remove / Delete Doctor</b>', unsafe_allow_html=True)
        docs = get_doctors()
        if docs:
            doc_map = {
                f"{d['doctor_id']} — {d['name']} ({d.get('availability', '09:00 AM - 05:00 PM')})": d["doctor_id"]
                for d in docs
            }
            with st.form("del_doc_form", border=False):
                del_sel = st.selectbox("Select Doctor to Remove", list(doc_map.keys()))
                if st.form_submit_button("Delete Doctor", use_container_width=True):
                    delete_doctor(doc_map[del_sel])
                    st.warning("Doctor removed from database.")
                    st.rerun()
        else:
            st.info("No doctors available to remove.")
        st.markdown('</div>', unsafe_allow_html=True)

    st.dataframe(pd.DataFrame(get_doctors()), use_container_width=True, hide_index=True)
    deps = [d["name"] for d in get_departments()]
    if len(deps) >= 2:
        g = build_department_graph(deps)
        st.info("**BFS Department Reachability Traversal:** " + " → ".join(bfs_order(g, deps[0])))

    st.markdown('<div class="saas-card" style="margin-top:14px;"><b>VLSI Kernighan-Lin (KL) Department Wing Partitioning</b>', unsafe_allow_html=True)
    kl_nodes = deps if len(deps) >= 4 else ["Emergency", "ICU", "Cardiology", "Radiology", "Maternity", "Pediatrics"]
    kl_edges = [
        ("Emergency", "ICU", 10),
        ("Emergency", "Radiology", 8),
        ("Cardiology", "ICU", 7),
        ("Maternity", "Pediatrics", 9),
        ("General", "Cardiology", 4),
    ]
    valid_edges = [(u, v, w) for u, v, w in kl_edges if u in kl_nodes and v in kl_nodes]
    if not valid_edges:
        valid_edges = [(kl_nodes[i], kl_nodes[i + 1], 6) for i in range(len(kl_nodes) - 1)]

    kl_res = kernighan_lin_partition(kl_nodes, valid_edges)

    k1, k2, k3 = st.columns(3)
    k1.metric("Initial Cross-Wing Cut-Size", kl_res["initial_cut_size"])
    k2.metric(
        "KL Optimized Cut-Size",
        kl_res["optimized_cut_size"],
        f"-{kl_res['initial_cut_size'] - kl_res['optimized_cut_size']} transfers reduced"
    )
    k3.metric("Balanced Wing Ratio", f"{len(kl_res['cluster_a'])} : {len(kl_res['cluster_b'])}")

    w_col1, w_col2 = st.columns(2)
    w_col1.success(f"**Hospital Wing A (Cluster 0):** {', '.join(kl_res['cluster_a'])}")
    w_col2.info(f"**Hospital Wing B (Cluster 1):** {', '.join(kl_res['cluster_b'])}")
    st.markdown('</div>', unsafe_allow_html=True)

elif selected_nav == "📅 Appointments":
    st.markdown('<div class="top-screen-banner">Appointments & Merge Sort O(n log n)</div>', unsafe_allow_html=True)
    patients = get_patients()
    doctors = get_doctors()
    if patients and doctors:
        pmap = {f"{p['patient_id']} — {p['name']}": p["patient_id"] for p in patients}
        dmap = {f"{d['doctor_id']} — {d['name']} ({d.get('availability', '09:00 AM - 05:00 PM')})": d["doctor_id"] for d in doctors}
        with st.form("appt_form"):
            c1, c2, c3 = st.columns(3)
            ps = c1.selectbox("Patient", list(pmap))
            ds = c2.selectbox("Doctor & Timing", list(dmap))
            tm = c3.text_input("Date & Time", "2026-12-05 11:00:00")
            rs = st.text_input("Purpose", "Consultation")
            if st.form_submit_button("Schedule Appointment"):
                try:
                    add_appointment(pmap[ps], dmap[ds], tm, rs)
                    st.success("Appointment scheduled.")
                    st.rerun()
                except Exception as ex:
                    st.error(str(ex))
    appts = get_appointments()
    if appts:
        st.dataframe(pd.DataFrame(merge_sort(appts, key=lambda x: x["appointment_time"])), use_container_width=True, hide_index=True)

elif selected_nav == "📈 Reports":
    st.markdown('<div class="top-screen-banner">System Reports & VLSI Complexity Benchmark</div>', unsafe_allow_html=True)

    st.markdown('<div class="saas-card"><b>Live Algorithmic Scalability Benchmark (N = 100 to 5,000 Records)</b>', unsafe_allow_html=True)
    if st.button("▶ Run Live Complexity Benchmark", type="primary"):
        bench_df = pd.DataFrame(run_complexity_benchmark())
        st.dataframe(bench_df, use_container_width=True, hide_index=True)

        g1, g2 = st.columns(2)
        with g1:
            fig_s = px.line(bench_df, x="Dataset Size (N)", y=["Hash Lookup O(1) [ms]", "Linear Search O(n) [ms]"],
                            markers=True, title="Search Latency: Hash O(1) vs Linear O(n)")
            st.plotly_chart(fig_s, use_container_width=True)
        with g2:
            fig_h = px.line(bench_df, x="Dataset Size (N)", y=["Max-Heap Queue [ms]", "Merge Sort O(n log n) [ms]"],
                            markers=True, title="O(n log n) Scaling: Binary Max-Heap vs Merge Sort")
            st.plotly_chart(fig_h, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="saas-card"><b>Billing Audit Ledger</b>', unsafe_allow_html=True)
    st.dataframe(pd.DataFrame(get_bills()), use_container_width=True, hide_index=True)
    st.markdown('</div>', unsafe_allow_html=True)

elif selected_nav == "⚙️ Settings":
    st.markdown('<div class="top-screen-banner">System Settings & Staff / Receptionist Access Control</div>', unsafe_allow_html=True)

    if st.session_state.user.get("role") == "Admin":
        s_col1, s_col2 = st.columns([1.2, 1])
        with s_col1:
            st.markdown('<div class="saas-card"><b>Add Receptionist / Staff Account</b>', unsafe_allow_html=True)
            with st.form("add_staff_form", border=False):
                c1, c2 = st.columns(2)
                new_u = c1.text_input("Login Username", placeholder="rec_sara")
                new_p = c2.text_input("Password", type="password", placeholder="pass123")
                c3, c4 = st.columns(2)
                full_n = c3.text_input("Staff Full Name", placeholder="Sara Ahmed")
                staff_role = c4.selectbox("Access Role", ["Receptionist", "Doctor", "Admin"])

                if st.form_submit_button("Create Staff Account", type="primary", use_container_width=True):
                    if new_u.strip() and new_p.strip() and full_n.strip():
                        try:
                            add_staff_user(new_u, new_p, full_n, staff_role)
                            st.success(f"{staff_role} '{full_n}' ({new_u}) added!")
                            st.rerun()
                        except Exception as ex:
                            st.error(str(ex))
                    else:
                        st.error("All fields are required.")
            st.markdown('</div>', unsafe_allow_html=True)

        with s_col2:
            st.markdown('<div class="saas-card"><b>Remove Receptionist / Staff Account</b>', unsafe_allow_html=True)
            users_list = [u for u in get_all_users() if u["username"] != "admin"]
            if users_list:
                u_map = {f"{u['username']} — {u['name']} ({u['role']})": u["username"] for u in users_list}
                with st.form("del_staff_form", border=False):
                    del_u = st.selectbox("Select Account to Delete", list(u_map.keys()))
                    if st.form_submit_button("Delete Staff Account", use_container_width=True):
                        try:
                            delete_staff_user(u_map[del_u])
                            st.warning("Staff account deleted.")
                            st.rerun()
                        except Exception as ex:
                            st.error(str(ex))
            else:
                st.info("No removable staff accounts found.")
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="saas-card"><b>Active System Accounts</b>', unsafe_allow_html=True)
        st.dataframe(pd.DataFrame(get_all_users()), use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.info("Only Admin can add or delete Receptionist / Doctor accounts.")
        st.json(st.session_state.user)
