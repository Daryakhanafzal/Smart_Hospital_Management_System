from datetime import datetime
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from auth import verify_login, ROLE_PAGES, get_all_users, add_staff_user, delete_staff_user
import database.db as db_mod
from database.db import (
    init_db, add_patient, get_patients, search_patient,
    add_doctor, delete_doctor, get_doctors, add_appointment, get_appointments,
    add_bed, get_beds, assign_bed, release_bed, add_emergency, get_emergencies,
    add_department, get_departments, add_bill, get_bills,
    get_pharmacy_stock, restock_medicine, dispense_medicine, get_counts,
)
from algorithms.emergency_heap import priority_order
from algorithms.merge_sort import merge_sort
from algorithms.department_graph import build_department_graph, bfs_order
from algorithms.vlsi_floorplanner import optimize_ward_floorplan
from algorithms.vlsi_maze_router import lee_maze_route
from algorithms.vlsi_partitioner import kernighan_lin_partition
from algorithms.benchmark import run_complexity_benchmark

add_medicine = getattr(db_mod, "add_medicine", None)
add_lab_report = getattr(db_mod, "add_lab_report", None)
update_lab_report = getattr(db_mod, "update_lab_report", None)
get_lab_reports = getattr(db_mod, "get_lab_reports", lambda patient_id=None: [])
add_doctor_review = getattr(db_mod, "add_doctor_review", None)
get_doctor_reviews = getattr(db_mod, "get_doctor_reviews", lambda patient_id=None: [])

CORE_DEPARTMENTS = [
    "Emergency",
    "ICU",
    "Cardiology",
    "Radiology",
    "General Medicine",
    "Pharmacy & OPD",
]

st.set_page_config(
    page_title="Smart Hospital Management System",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="collapsed",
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
        "allowed_pages": ROLE_PAGES.get(saved_r, ROLE_PAGES["Admin"]),
    }


def _department_options():
    db_depts = [d["name"] for d in get_departments() if d.get("name")]
    merged = []
    for name in db_depts + CORE_DEPARTMENTS:
        if name not in merged:
            merged.append(name)
    return merged


def _is_radiology_report(row):
    text = f"{row.get('test_name', '')} {row.get('condition_note', '')} {row.get('result_value', '')}".lower()
    keywords = ("radiology", "x-ray", "xray", "ct", "mri", "ultrasound", "scan", "imaging")
    return any(k in text for k in keywords)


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

                username = st.text_input("Username", value="", placeholder=f"Enter {st.session_state.login_role.lower()} username")
                password = st.text_input("Password", value="", type="password", placeholder="Enter password")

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
                        "allowed_pages": ROLE_PAGES["Admin"],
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

    now_label = datetime.now().strftime("%I:%M %p")
    h_search, h_status = st.columns([2.2, 1.3])
    with h_search:
        q = st.text_input(
            "Search",
            placeholder="🔍 Search patient or doctor by ID, name, or department...",
            label_visibility="collapsed",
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
            <span style="color:#64748b; font-size:0.82rem;">Last Updated: {html.escape(now_label)}</span>
            <span style="background:#ffffff; border:1px solid #cbd5e1; padding:5px 12px; border-radius:20px; font-size:0.85rem; font-weight:700; color:#0f172a;">
                👤 {html.escape(str(st.session_state.user['name']))} ({html.escape(str(st.session_state.user['role']))})
            </span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<h3 style='margin: 4px 0 0 0; color:#0f172a;'>Executive Dashboard</h3><p style='color:#64748b; font-size:0.88rem; margin-bottom:12px;'>Real-Time Hospital Overview</p>", unsafe_allow_html=True)

    counts = get_counts()
    beds_all = get_beds()
    total_beds_real = counts.get("total_beds") if "total_beds" in counts else len(beds_all)
    avail_beds_real = counts.get("available_beds", 0)
    crit_real = counts.get("critical_patients", 0)
    docs_real = counts.get("doctors", 0)
    pats_real = counts.get("patients", 0)

    total_patients_display = f"{pats_real:,}"
    avail_beds_display = f"{avail_beds_real} / {max(total_beds_real, 1)}"
    crit_display = f"{crit_real}"
    docs_display = f"{docs_real}"

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(f"""
        <div class="saas-card" style="display:flex; align-items:center; gap:14px;">
            <div style="background:#dbeafe; color:#1d4ed8; width:46px; height:46px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:1.3rem; flex-shrink:0;">👥</div>
            <div>
                <div class="kpi-label">Registered Patients</div>
                <div class="kpi-number">{total_patients_display}</div>
                <div class="kpi-delta-up">Live DB</div>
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
                <div class="kpi-delta-up">Ward Capacity</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with k3:
        st.markdown(f"""
        <div class="saas-card" style="display:flex; align-items:center; gap:14px;">
            <div style="background:#fee2e2; color:#dc2626; width:46px; height:46px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:1.3rem; flex-shrink:0;">⚠️</div>
            <div>
                <div class="kpi-label">Critical Cases</div>
                <div class="kpi-number">{crit_display}</div>
                <div class="kpi-delta-down">Triage Queue</div>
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
                <div class="kpi-delta-up">On Roster</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    m_left, m_mid, m_right = st.columns([1.65, 1.05, 0.95])

    with m_left:
        st.markdown('<div class="saas-card"><b>Hospital Ward Overview</b>', unsafe_allow_html=True)
        if beds_all:
            ward_summary = {}
            for b in beds_all:
                w = b.get("ward", "General Medicine")
                ward_summary.setdefault(w, {"Occupied": 0, "Available": 0})
                if b.get("status") == "Occupied":
                    ward_summary[w]["Occupied"] += 1
                else:
                    ward_summary[w]["Available"] += 1
            rows_w = []
            for w, st_counts in ward_summary.items():
                rows_w.append({"Ward": w, "Status": "Occupied", "Beds": st_counts["Occupied"]})
                rows_w.append({"Ward": w, "Status": "Available", "Beds": st_counts["Available"]})
            ward_df = pd.DataFrame(rows_w)
        else:
            ward_df = pd.DataFrame({
                "Ward": ["General Medicine", "General Medicine", "ICU", "ICU", "Emergency", "Emergency", "Cardiology", "Cardiology"],
                "Status": ["Occupied", "Available"] * 4,
                "Beds": [0, 0] * 4,
            })
        fig_bar = px.bar(
            ward_df, x="Ward", y="Beds", color="Status", barmode="group",
            color_discrete_map={"Occupied": "#1d63dc", "Available": "#2bb673"},
        )
        fig_bar.update_layout(
            height=245, margin=dict(l=10, r=10, t=10, b=10),
            paper_bgcolor="white", plot_bgcolor="white",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title=""),
        )
        st.plotly_chart(fig_bar, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with m_mid:
        st.markdown('<div class="saas-card"><b>Live Heap Priorities</b>', unsafe_allow_html=True)
        heap_live = priority_order(get_emergencies())
        coords = [
            (0.5, 0.85, "#ef4444"),
            (0.28, 0.52, "#f87171"), (0.72, 0.52, "#f87171"),
            (0.15, 0.18, "#fca5a5"), (0.40, 0.18, "#fca5a5"),
            (0.60, 0.18, "#fca5a5"), (0.85, 0.18, "#fca5a5"),
        ]
        edges = [
            ((0.5, 0.85), (0.28, 0.52)), ((0.5, 0.85), (0.72, 0.52)),
            ((0.28, 0.52), (0.15, 0.18)), ((0.28, 0.52), (0.40, 0.18)),
            ((0.72, 0.52), (0.60, 0.18)), ((0.72, 0.52), (0.85, 0.18)),
        ]
        fig_heap = go.Figure()
        active_n = min(len(heap_live), len(coords))
        for idx, ((x0, y0), (x1, y1)) in enumerate(edges):
            if idx < active_n - 1:
                fig_heap.add_shape(type="line", x0=x0, y0=y0, x1=x1, y1=y1, line=dict(color="#64748b", width=2))

        if active_n > 0:
            shown_nodes = [
                (coords[i][0], coords[i][1], str(heap_live[i].get("priority", "")), coords[i][2])
                for i in range(active_n)
            ]
            fig_heap.add_trace(go.Scatter(
                x=[n[0] for n in shown_nodes], y=[n[1] for n in shown_nodes],
                mode="markers+text",
                marker=dict(size=32, color=[n[3] for n in shown_nodes], line=dict(color="white", width=2)),
                text=[n[2] for n in shown_nodes],
                textfont=dict(color="white", size=12, family="Arial Black"),
                hoverinfo="skip",
            ))
        else:
            fig_heap.add_annotation(text="No emergency records in heap", x=0.5, y=0.5, showarrow=False, font_color="#64748b")

        fig_heap.update_xaxes(range=[0.02, 0.98], visible=False)
        fig_heap.update_yaxes(range=[0.02, 1.0], visible=False)
        fig_heap.update_layout(height=245, margin=dict(l=5, r=5, t=10, b=5), paper_bgcolor="white", plot_bgcolor="white", showlegend=False)
        st.plotly_chart(fig_heap, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with m_right:
        st.markdown('<div class="saas-card"><b>Bed Utilization</b>', unsafe_allow_html=True)
        occ_cnt = max(total_beds_real - avail_beds_real, 0)
        util_pct = int(round((occ_cnt / total_beds_real) * 100)) if total_beds_real > 0 else 0
        fig_donut = go.Figure(data=[go.Pie(
            values=[util_pct, max(100 - util_pct, 0)], hole=0.72,
            marker_colors=["#2bb673", "#e2e8f0"],
            textinfo="none", hoverinfo="skip",
        )])
        fig_donut.add_annotation(text=f"<b>{util_pct}%</b>", x=0.5, y=0.5, font_size=24, showarrow=False, font_color="#0f172a")
        fig_donut.update_layout(height=210, margin=dict(l=10, r=10, t=10, b=5), showlegend=False, paper_bgcolor="white")
        st.plotly_chart(fig_donut, use_container_width=True)
        st.markdown("<div style='text-align:center; color:#475569; font-size:0.85rem; font-weight:600;'>Target: 75-85%</div></div>", unsafe_allow_html=True)

    b_left, b_right = st.columns([2.2, 1.3])
    with b_left:
        recent_emerg = get_emergencies()
        recent_bills = get_bills()
        act_items = []
        if recent_emerg:
            top_e = recent_emerg[-1]
            pid_s = html.escape(str(top_e.get("patient_id", "")))
            sev_s = html.escape(str(top_e.get("severity", "High")))
            tm_s = html.escape(str(top_e.get("created_at", "Just now")))
            act_items.append((f"🔴 Emergency case logged for Patient {pid_s} ({sev_s})", tm_s))
        occ_beds_list = [b for b in beds_all if b.get("status") == "Occupied"]
        if occ_beds_list:
            b0 = occ_beds_list[0]
            bid_s = html.escape(str(b0.get("bed_id", "")))
            bpid_s = html.escape(str(b0.get("patient_id", "")))
            act_items.append((f"🟢 Bed {bid_s} occupied by {bpid_s}", "Active"))
        if recent_bills:
            b_last = recent_bills[0]
            bill_s = html.escape(str(b_last.get("bill_id", "")))
            amt_s = f"{int(float(b_last.get('amount', 0))):,}"
            btm_s = html.escape(str(b_last.get("created_time", "")))
            act_items.append((f"💳 Bill {bill_s} generated ({amt_s} PKR)", btm_s))
        if not act_items:
            act_items.append(("ℹ️ System initialized with live database records", html.escape(now_label)))

        shown_items = act_items[:3]
        html_rows = ""
        for idx, (txt, tm) in enumerate(shown_items):
            border_css = "border-bottom:1px solid #f1f5f9; padding-bottom:6px;" if idx < len(shown_items) - 1 else ""
            top_css = "margin-top:10px;" if idx == 0 else "margin-top:8px;"
            html_rows += f"""
            <div style="{top_css} display:flex; justify-content:space-between; gap:8px; {border_css}">
                <span>{txt}</span>
                <span style="color:#64748b; font-size:0.82rem; white-space:nowrap;">{tm}</span>
            </div>
            """

        st.markdown(f"""
        <div class="saas-card">
            <b style="font-size:1rem; color:#0f172a;">Recent Activities</b>
            {html_rows}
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
            pid_in = st.text_input("Patient ID", placeholder="e.g. P1047")
            pname_in = st.text_input("Patient Name (Optional)", placeholder="Full Name")
            symptom_in = st.selectbox("Symptom", ["Chest Pain", "High Fever", "Shortness of Breath", "Dizziness", "Minor Injury"])
            severity_in = st.selectbox("Severity", ["Critical", "High", "Medium", "Low"])
            sev_score_map = {"Critical": 95, "High": 80, "Medium": 60, "Low": 40}

            submitted = st.form_submit_button("✚ Add to Queue", type="primary", use_container_width=True)
            if submitted and pid_in.strip():
                clean_pid = pid_in.strip()
                existing = search_patient(clean_pid)
                if not existing:
                    disp_name = pname_in.strip() if pname_in.strip() else f"Patient {clean_pid}"
                    add_patient(clean_pid, disp_name, 35, "Other", "N/A", symptom_in)
                add_emergency(clean_pid, sev_score_map[severity_in], symptom_in, severity_in, symptom_in)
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
                unsafe_allow_html=True,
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
                    fig_maze.add_shape(
                        type="rect", x0=c, y0=y_bottom, x1=c + 1, y1=y_bottom + 1,
                        fillcolor="#cbd5e1", line=dict(color="#94a3b8", width=1),
                    )

        path_x = [c + 0.5 for (_, c) in maze_res["path"]]
        path_y = [7 - r + 0.5 for (r, _) in maze_res["path"]]

        fig_maze.add_trace(go.Scatter(
            x=path_x, y=path_y,
            mode="lines+markers",
            line=dict(color="#dc2626", width=4),
            marker=dict(size=6, color="#dc2626"),
            name="Lee's Optimal Route",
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
                hoverinfo="skip",
            ))

        fig_maze.update_xaxes(range=[0, 12], visible=False)
        fig_maze.update_yaxes(range=[0, 8], visible=False)
        fig_maze.update_layout(
            height=315, margin=dict(l=6, r=6, t=6, b=6),
            paper_bgcolor="#f8fafc", plot_bgcolor="#f8fafc",
            legend=dict(orientation="h", yanchor="top", y=-0.02, xanchor="center", x=0.5),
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

    f1, f2, f3, f4 = st.columns([1.2, 1.0, 1.4, 1.1])
    with f1:
        ward_type = st.selectbox("Ward Type:", ["All Wards", "Emergency", "ICU", "Cardiology", "General Medicine"])
    with f2:
        room_count = st.selectbox("Matrix Rooms:", [10, 8, 6])
    with f4:
        st.write("")
        if st.button("Optimize Layout", type="primary", use_container_width=True):
            st.session_state.sa_seed += 7
            st.rerun()

    wards_cfg = {
        "Emergency": (10, 8), "ICU": (10, 8), "Radiology": (9, 7),
        "Cardiology": (9, 7), "General Medicine": (10, 8), "Pharmacy & OPD": (8, 6),
    }
    flows_cfg = {
        ("Emergency", "ICU"): 9.5, ("Emergency", "Radiology"): 8.0,
        ("Emergency", "General Medicine"): 7.5, ("ICU", "Radiology"): 7.0,
        ("Cardiology", "ICU"): 7.0, ("Pharmacy & OPD", "Emergency"): 6.0,
    }
    sa_res = optimize_ward_floorplan(wards_cfg, flows_cfg, iterations=1200, seed=st.session_state.sa_seed)

    st.markdown("<div style='font-weight:800; color:#0f172a; margin: 10px 0 8px 0;'>Ward Floorplanner - 2D Visual Matrix Layout</div>", unsafe_allow_html=True)

    beds_db = get_beds()
    filtered_beds = beds_db if ward_type == "All Wards" else [b for b in beds_db if b.get("ward") == ward_type]

    occupied_nums = set()
    for b in filtered_beds:
        bid = str(b.get("bed_id", ""))
        if b.get("status") == "Occupied" and bid.startswith("Room "):
            try:
                occupied_nums.add(int(bid.replace("Room ", "").strip()))
            except ValueError:
                pass

    rows_needed = (room_count + 4) // 5
    for row_idx in range(rows_needed):
        cols = st.columns(5)
        for col_idx in range(5):
            r_num = row_idx * 5 + col_idx + 1
            if r_num > room_count:
                continue
            if r_num in occupied_nums:
                bg, border, status_txt = "#f9c6cb", "1.5px solid #e11d48", "Occupied"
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
        <div><span style="display:inline-block; width:14px; height:14px; background:#f9c6cb; border:1px solid #e11d48; vertical-align:middle; margin-right:6px;"></span>Occupied</div>
        <div><span style="display:inline-block; width:14px; height:14px; background:#c6f1ce; border:1px solid #16a34a; vertical-align:middle; margin-right:6px;"></span>Available</div>
    </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div style="background:#dcfce7; border:1px solid #86efac; color:#14532d; padding:11px 16px; border-radius:10px; font-weight:700; display:flex; align-items:center; gap:10px; margin-bottom:14px;">
        <span style="background:#16a34a; color:white; border-radius:50%; width:22px; height:22px; display:inline-flex; align-items:center; justify-content:center; font-size:0.8rem; flex-shrink:0;">✓</span>
        <span>Simulated Annealing Optimized: Wirelength reduced from {sa_res['initial_wirelength']}m to {sa_res['optimized_wirelength']}m (-{sa_res['reduction_pct']}%)</span>
    </div>
    """, unsafe_allow_html=True)

    patients_db = get_patients()
    b_col1, b_col2 = st.columns(2)

    with b_col1:
        st.markdown('<div class="saas-card"><b>Admit Patient to Available Bed / Room</b>', unsafe_allow_html=True)
        avail_rooms = [b["bed_id"] for b in filtered_beds if b["status"] == "Available"] or [b["bed_id"] for b in beds_db if b["status"] == "Available"]
        if avail_rooms and patients_db:
            with st.form("live_assign_bed", border=False):
                sel_room = st.selectbox("Available Bed / Room", avail_rooms)
                sel_pat = st.selectbox("Patient", [f"{p['patient_id']} — {p['name']}" for p in patients_db])
                if st.form_submit_button("Assign Bed / Room", type="primary", use_container_width=True):
                    try:
                        assign_bed(sel_room, sel_pat.split(" — ")[0])
                        st.rerun()
                    except Exception as ex:
                        st.error(str(ex))
        else:
            st.info("No available beds/rooms right now.")
        st.markdown('</div>', unsafe_allow_html=True)

    with b_col2:
        st.markdown('<div class="saas-card"><b>Discharge / Release Occupied Bed / Room</b>', unsafe_allow_html=True)
        occ_rooms = [b for b in beds_db if b["status"] == "Occupied"]
        if occ_rooms:
            with st.form("live_release_bed", border=False):
                rel_choice = st.selectbox(
                    "Occupied Bed / Room",
                    [f"{b['bed_id']} ({b['patient_id']} — {b.get('patient_name', '')})" for b in occ_rooms],
                )
                if st.form_submit_button("Release Bed / Room", use_container_width=True):
                    release_bed(rel_choice.split(" (")[0])
                    st.rerun()
        else:
            st.info("All beds/rooms are currently available.")
        st.markdown('</div>', unsafe_allow_html=True)

    if beds_db:
        st.markdown('<div class="saas-card"><b>Live Bed & Ward Register</b>', unsafe_allow_html=True)
        st.dataframe(pd.DataFrame(beds_db), use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)

# =========================================================
# LAB REPORTS & DOCTOR CLINICAL REVIEWS
# =========================================================
elif selected_nav == "🧪 Lab Reports":
    st.markdown('<div class="top-screen-banner">Lab Reports & Doctor Clinical Reviews</div>', unsafe_allow_html=True)

    if not callable(add_lab_report) or not callable(add_doctor_review):
        st.error("Lab report and doctor review database functions are missing in database/db.py.")
        st.stop()

    patients = get_patients()
    doctors = get_doctors()
    pmap = {f"{p['patient_id']} — {p['name']}": p["patient_id"] for p in patients}
    dmap = {f"{d['doctor_id']} — {d['name']} ({d.get('department', 'General Medicine')})": d["doctor_id"] for d in doctors}

    tab_lab, tab_rev, tab_summary = st.tabs(["🧪 Lab Tests & Reports", "🩺 Doctor / General Medicine Review", "📋 Patient Case Summary"])

    with tab_lab:
        l_col1, l_col2 = st.columns([1.15, 1.25])
        with l_col1:
            st.markdown('<div class="saas-card"><b>Order / Log Lab Test</b>', unsafe_allow_html=True)
            if pmap:
                with st.form("add_lab_form", border=False):
                    sel_p = st.selectbox("Patient", list(pmap.keys()))
                    sel_d = st.selectbox("Referring Doctor (Optional)", ["None"] + list(dmap.keys()))
                    test_name = st.selectbox(
                        "Lab Test",
                        ["CBC (Complete Blood Count)", "ECG & Cardiac Enzymes", "Chest X-Ray", "Blood Glucose / HbA1c", "Liver / Kidney Panel", "Other Lab Test"],
                    )
                    custom_test = st.text_input("Custom Test Name (if Other)", placeholder="e.g. CT Scan / Ultrasound / CRP")
                    cond_note = st.text_input("Patient Condition / Reason", placeholder="e.g. Fever for 3 days, chest discomfort")
                    res_val = st.text_input("Lab Findings / Result", value="Pending")
                    res_status = st.selectbox("Report Status", ["Pending", "Completed"])

                    if st.form_submit_button("Save Lab Record", type="primary", use_container_width=True):
                        try:
                            final_test = custom_test.strip() if test_name == "Other Lab Test" and custom_test.strip() else test_name
                            ref_doc = dmap[sel_d] if sel_d != "None" else None
                            add_lab_report(pmap[sel_p], final_test, ref_doc, cond_note, res_val, res_status)
                            st.success("Lab record saved.")
                            st.rerun()
                        except Exception as ex:
                            st.error(str(ex))
            else:
                st.info("Register a patient first.")
            st.markdown('</div>', unsafe_allow_html=True)

        with l_col2:
            st.markdown('<div class="saas-card"><b>Update Lab Report Result</b>', unsafe_allow_html=True)
            lab_rows = get_lab_reports()
            if lab_rows and callable(update_lab_report):
                rep_map = {
                    f"#{r['report_id']} — {r['patient_id']} ({r['patient_name']}) | {r['test_name']} [{r['status']}]": r
                    for r in lab_rows
                }
                with st.form("upd_lab_form", border=False):
                    sel_rep_key = st.selectbox("Select Lab Report", list(rep_map.keys()))
                    chosen_rep = rep_map[sel_rep_key]
                    new_res = st.text_area("Report Findings / Values", value=chosen_rep.get("result_value", ""), height=80)
                    new_st = st.selectbox("Status", ["Completed", "Pending"], index=0 if chosen_rep.get("status") == "Completed" else 1)

                    if st.form_submit_button("Update Report", type="primary", use_container_width=True):
                        update_lab_report(chosen_rep["report_id"], new_res, new_st)
                        st.success("Lab report updated.")
                        st.rerun()
            else:
                st.info("No lab reports recorded yet.")
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="saas-card"><b>Lab & Radiology Reports</b>', unsafe_allow_html=True)
        if lab_rows:
            f_col1, f_col2 = st.columns([1.2, 1.8])
            only_rad = f_col1.checkbox("🩻 Show Radiology / Scans Only", value=False)
            search_rep = f_col2.text_input("Filter by Patient ID, Name, or Test", placeholder="e.g. P1047 or Chest X-Ray")

            shown_reports = lab_rows
            if only_rad:
                shown_reports = [r for r in shown_reports if _is_radiology_report(r)]
            if search_rep and search_rep.strip():
                sterm = search_rep.strip().lower()
                shown_reports = [
                    r for r in shown_reports
                    if sterm in str(r.get("patient_id", "")).lower()
                    or sterm in str(r.get("patient_name", "")).lower()
                    or sterm in str(r.get("test_name", "")).lower()
                ]

            if shown_reports:
                st.dataframe(pd.DataFrame(shown_reports), use_container_width=True, hide_index=True)

                dl_map = {
                    f"Report #{r['report_id']} — {r['patient_id']} ({r['patient_name']}) | {r['test_name']}": r
                    for r in shown_reports
                }
                sel_dl_key = st.selectbox("Select Report to Download Slip", list(dl_map.keys()), key="dl_lab_rep")
                dl_r = dl_map[sel_dl_key]
                rep_txt = (
                    "========================================\n"
                    "      SMART HOSPITAL LAB / SCAN REPORT  \n"
                    "========================================\n"
                    f"Report ID   : #{dl_r['report_id']}\n"
                    f"Date / Time : {dl_r.get('created_at', '')}\n"
                    f"Patient     : {dl_r['patient_id']} - {dl_r['patient_name']}\n"
                    f"Doctor      : {dl_r.get('doctor_name') or 'N/A'}\n"
                    f"Test / Scan : {dl_r['test_name']}\n"
                    f"Condition   : {dl_r.get('condition_note') or 'N/A'}\n"
                    f"Status      : {dl_r['status']}\n"
                    "----------------------------------------\n"
                    f"Findings / Result:\n{dl_r.get('result_value') or 'Pending'}\n"
                    "========================================\n"
                )
                st.download_button(
                    "📄 Download Selected Report (.txt)",
                    data=rep_txt,
                    file_name=f"Lab_Report_{dl_r['report_id']}_{dl_r['patient_id']}.txt",
                    mime="text/plain",
                    use_container_width=True,
                )
            else:
                st.info("No matching lab or radiology reports found.")
        else:
            st.info("No lab reports available.")
        st.markdown('</div>', unsafe_allow_html=True)

    with tab_rev:
        st.markdown('<div class="saas-card"><b>Doctor / General Medicine Review of Patient</b>', unsafe_allow_html=True)
        if pmap and dmap:
            with st.form("doc_review_form", border=False):
                c1, c2, c3 = st.columns(3)
                rp = c1.selectbox("Patient", list(pmap.keys()), key="rev_p")
                rd = c2.selectbox("Reviewing Doctor", list(dmap.keys()), key="rev_d")
                rdept = c3.selectbox("Department", _department_options(), key="rev_dept")
                cond_sum = st.text_input("Patient Condition / History", placeholder="e.g. Admitted with high fever & body ache; blood test ordered")
                doc_rev = st.text_area("Doctor Review & Clinical Notes", placeholder="e.g. Lab reports reviewed; hydration advised, monitor vitals", height=85)
                fup_note = st.text_input("General Medicine / Follow-up Note", placeholder="e.g. Follow up in General Medicine OPD after 48 hours")

                if st.form_submit_button("Save Doctor Review", type="primary", use_container_width=True):
                    try:
                        add_doctor_review(pmap[rp], dmap[rd], cond_sum, doc_rev, rdept, fup_note)
                        st.success("Doctor review saved.")
                        st.rerun()
                    except Exception as ex:
                        st.error(str(ex))
        else:
            st.info("Ensure at least one patient and one doctor exist.")
        st.markdown('</div>', unsafe_allow_html=True)

        rev_rows = get_doctor_reviews()
        st.markdown('<div class="saas-card"><b>Recorded Doctor Reviews</b>', unsafe_allow_html=True)
        if rev_rows:
            st.dataframe(pd.DataFrame(rev_rows), use_container_width=True, hide_index=True)
        else:
            st.info("No doctor reviews added yet.")
        st.markdown('</div>', unsafe_allow_html=True)

    with tab_summary:
        if pmap:
            sum_p_key = st.selectbox("Select Patient for Complete Lab & Review View", list(pmap.keys()), key="sum_p")
            sum_pid = pmap[sum_p_key]
            p_labs = get_lab_reports(sum_pid)
            p_revs = get_doctor_reviews(sum_pid)

            st.markdown('<div class="saas-card"><b>Patient Lab Reports</b>', unsafe_allow_html=True)
            if p_labs:
                st.dataframe(pd.DataFrame(p_labs), use_container_width=True, hide_index=True)
            else:
                st.info("No lab reports for this patient.")
            st.markdown('</div>', unsafe_allow_html=True)

            st.markdown('<div class="saas-card"><b>Doctor Reviews & Notes</b>', unsafe_allow_html=True)
            if p_revs:
                for rv in p_revs:
                    st.markdown(f"""
                    <div style="border-bottom:1px solid #e2e8f0; padding:8px 0;">
                        <b>{html.escape(str(rv['doctor_name']))}</b> ({html.escape(str(rv['department']))}) — <span style="color:#64748b; font-size:0.82rem;">{html.escape(str(rv['created_at']))}</span><br>
                        <b>Condition:</b> {html.escape(str(rv['condition_summary']))}<br>
                        <b>Review:</b> {html.escape(str(rv['doctor_review']))}<br>
                        <b>Follow-up:</b> {html.escape(str(rv.get('follow_up_note') or 'None'))}
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("No doctor reviews for this patient.")
            st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.info("No patients available.")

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
            p_ids = list(pmap.keys())
            med_names = ["None"] + [m["medicine"] for m in get_pharmacy_stock()]

            with st.form("billing_form", border=False):
                if p_ids:
                    sel_pid = st.selectbox("Patient ID", p_ids)
                else:
                    sel_pid = st.text_input("Patient ID", placeholder="Enter Patient ID")
                sel_srv = st.selectbox("Service", ["Consultation", "Lab Diagnostics", "Emergency Triage", "Ward Stay"])
                cm1, cm2 = st.columns([1.7, 0.9])
                sel_med = cm1.selectbox("Dispense Medicine (Optional)", med_names)
                med_qty = cm2.number_input("Qty", min_value=1, max_value=50, value=1)
                amt_val = st.number_input("Amount (PKR)", min_value=100, max_value=500000, value=2500, step=100)

                if st.form_submit_button("Generate Bill", type="primary", use_container_width=True):
                    try:
                        if not str(sel_pid).strip():
                            st.error("Patient ID is required.")
                        else:
                            srv_label = sel_srv
                            if sel_med != "None":
                                dispense_medicine(sel_med, int(med_qty))
                                srv_label = f"{sel_srv} + {sel_med} (x{int(med_qty)})"
                            now_dt = datetime.now()
                            now_time = now_dt.strftime("%I:%M %p")
                            now_date = now_dt.strftime("%Y-%m-%d")
                            new_bid = f"#{now_dt.year}-{100 + len(get_bills()) + 1}"
                            add_bill(new_bid, str(sel_pid).strip(), srv_label, amt_val, now_time)
                            st.session_state.latest_slip = {
                                "bill_id": new_bid,
                                "patient_id": str(sel_pid).strip(),
                                "patient_name": pmap.get(str(sel_pid).strip(), "Registered Patient"),
                                "service": srv_label,
                                "amount": int(amt_val),
                                "time": now_time,
                                "date": now_date,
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
                        <div><b>Receipt No :</b> {html.escape(str(s['bill_id']))}</div>
                        <div><b>Date / Time:</b> {html.escape(str(s['date']))} | {html.escape(str(s['time']))}</div>
                        <div><b>Patient    :</b> {html.escape(str(s['patient_id']))} — {html.escape(str(s['patient_name']))}</div>
                        <div><b>Service    :</b> {html.escape(str(s['service']))}</div>
                    </div>
                    <div style="border-top:1px dashed #94a3b8; margin-top:10px; padding-top:8px; display:flex; justify-content:space-between; font-size:1rem; font-weight:900; color:#16a34a;">
                        <span>TOTAL PAID:</span>
                        <span>{int(s['amount']):,} PKR</span>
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
                    use_container_width=True,
                )

            st.markdown('<div class="saas-card"><b>Recent Transactions</b><div style="margin-top:8px;">', unsafe_allow_html=True)
            for b in get_bills()[:5]:
                st.markdown(f"""
                <div style="display:flex; justify-content:space-between; padding:7px 4px; border-bottom:1px solid #f1f5f9; font-weight:600; color:#0f172a; font-size:0.9rem;">
                    <span>{html.escape(str(b['bill_id']))}</span>
                    <span>|</span>
                    <span>{int(b['amount']):,} PKR</span>
                    <span>|</span>
                    <span style="color:#64748b;">{html.escape(str(b['created_time']))}</span>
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

            if low_meds:
                alert_med = low_meds[0]
                a_col1, a_col2 = st.columns([2.2, 1])
                with a_col1:
                    st.markdown(f"""
                    <div style="background:#fee2e2; border:1px solid #fecaca; color:#b91c1c; padding:11px 14px; border-radius:10px; font-weight:700; font-size:0.9rem;">
                        ⚠️ Alert: {html.escape(str(alert_med))} stock is low!
                    </div>
                    """, unsafe_allow_html=True)
                with a_col2:
                    if st.button("Order More", type="primary", use_container_width=True):
                        restock_medicine(alert_med, 50)
                        st.rerun()
            else:
                st.success("All pharmacy stock items are above reorder level.")

    with tab_pharm:
        st.markdown('<div class="saas-card"><b>Add New Medicine to Pharmacy Stock</b>', unsafe_allow_html=True)
        if callable(add_medicine):
            with st.form("add_med_form", border=False):
                m1, m2, m3 = st.columns([1.8, 1.0, 1.0])
                new_med = m1.text_input("Medicine Name", placeholder="e.g. Azithromycin 500mg")
                init_stk = m2.number_input("Initial Stock", min_value=1, max_value=10000, value=50, step=5)
                reorder_lvl = m3.number_input("Reorder Level", min_value=1, max_value=5000, value=25, step=5)

                if st.form_submit_button("✚ Add Medicine", type="primary", use_container_width=True):
                    try:
                        add_medicine(new_med, int(init_stk), int(reorder_lvl))
                        st.success(f"'{new_med.strip()}' added to pharmacy stock.")
                        st.rerun()
                    except Exception as ex:
                        st.error(str(ex))
        else:
            st.info("add_medicine function not available in database/db.py.")
        st.markdown('</div>', unsafe_allow_html=True)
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
            dept_list = _department_options()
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
    deps = _department_options()
    if len(deps) >= 2:
        g = build_department_graph(deps)
        st.info("**BFS Department Reachability Traversal:** " + " → ".join(bfs_order(g, deps[0])))

    st.markdown('<div class="saas-card" style="margin-top:14px;"><b>VLSI Kernighan-Lin (KL) Department Wing Partitioning</b>', unsafe_allow_html=True)
    kl_nodes = deps[:6] if len(deps) >= 4 else CORE_DEPARTMENTS
    kl_edges = [
        ("Emergency", "ICU", 10),
        ("Emergency", "Radiology", 8),
        ("Cardiology", "ICU", 7),
        ("General Medicine", "Pharmacy & OPD", 6),
        ("General Medicine", "Cardiology", 4),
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
        f"-{kl_res['initial_cut_size'] - kl_res['optimized_cut_size']} transfers reduced",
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
            tm = c3.text_input("Date & Time", value=datetime.now().strftime("%Y-%m-%d 11:00:00"))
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
            fig_s = px.line(
                bench_df, x="Dataset Size (N)", y=["Hash Lookup O(1) [ms]", "Linear Search O(n) [ms]"],
                markers=True, title="Search Latency: Hash O(1) vs Linear O(n)",
            )
            st.plotly_chart(fig_s, use_container_width=True)
        with g2:
            fig_h = px.line(
                bench_df, x="Dataset Size (N)", y=["Max-Heap Queue [ms]", "Merge Sort O(n log n) [ms]"],
                markers=True, title="O(n log n) Scaling: Binary Max-Heap vs Merge Sort",
            )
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
                new_p = c2.text_input("Password", type="password", placeholder="Enter password")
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
