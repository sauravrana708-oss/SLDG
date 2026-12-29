import hashlib
import html
import json
import re
import secrets
from datetime import date, datetime, timedelta
from pathlib import Path
from zipfile import BadZipFile

import pandas as pd
import streamlit as st
from docx.opc.exceptions import PackageNotFoundError
from pypdf.errors import PdfReadError

from career_data import (
    APPLICATION_STATUSES,
    CAREERS,
    CAREER_BY_ID,
    INSTITUTIONS,
    INTERVIEW_QUESTIONS,
    LEARNING_RESOURCES,
    PATHWAYS,
    PLACEMENT_STAGES,
    QUESTIONS,
    SOFT_SKILLS,
)
from sldg_core import (
    analyze_resume,
    create_connection,
    extract_resume,
    hash_password,
    score_assessment,
    verify_password,
)
from sldg_assistant import (
    CopilotAssistantError,
    copilot_setup_status,
    generate_copilot_reply,
)


st.set_page_config(
    page_title="SLDG | Student Career Journey",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = Path(__file__).resolve().with_name("sldg.db")


@st.cache_resource
def database_connection(database_path):
    return create_connection(database_path)


conn = database_connection(str(DB_PATH))


def tx(english, hinglish):
    return hinglish if st.session_state.get("language", "Hinglish") == "Hinglish" else english


def localize(value):
    if isinstance(value, (tuple, list)) and len(value) == 2:
        return value[1] if st.session_state.get("language", "Hinglish") == "Hinglish" else value[0]
    return str(value)


def escaped(value):
    return html.escape(str(value), quote=True)


st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');
    :root{--bg:#080d19;--panel:#111b2e;--muted:#9aabc4;--cyan:#58e5f2;--violet:#9c8cff;--line:rgba(148,163,184,.17)}
    html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
    .stApp{background:radial-gradient(ellipse at 10% 0%,rgba(35,190,218,.13),transparent 34%),radial-gradient(ellipse at 90% 8%,rgba(128,92,255,.12),transparent 34%),var(--bg);color:#edf4ff}
    header[data-testid="stHeader"]{background:transparent}
    #MainMenu,footer{visibility:hidden}
    section[data-testid="stSidebar"]{background:linear-gradient(180deg,#0e182a,#090f1c);border-right:1px solid var(--line)}
    section[data-testid="stSidebar"] .block-container{padding:1.1rem .9rem}
    [data-testid="stMainBlockContainer"]{padding-top:1.3rem;padding-right:345px;max-width:none}
    h1,h2,h3{font-family:'Space Grotesk',sans-serif;letter-spacing:-.45px}
    h2{margin-top:1.25rem}
    .brand{font:700 1.9rem 'Space Grotesk';color:#62e9f2;letter-spacing:-1px}
    .brand-sub{color:#91a5c1;font-size:.76rem;line-height:1.4}
    .hero{position:relative;overflow:hidden;padding:clamp(22px,4vw,38px);border-radius:25px;border:1px solid rgba(88,229,242,.22);background:linear-gradient(120deg,rgba(16,34,55,.97),rgba(39,30,75,.86));box-shadow:0 18px 60px rgba(0,0,0,.22);margin:8px 0 22px}
    .hero:after{content:"";position:absolute;width:230px;height:230px;right:-100px;top:-130px;border-radius:50%;background:rgba(88,229,242,.12);filter:blur(4px)}
    .hero-with-art{padding-right:250px;min-height:205px}
    .hero-art{position:absolute;right:18px;top:50%;width:210px;transform:translateY(-50%);filter:drop-shadow(0 14px 28px rgba(73,120,255,.24));pointer-events:none}
    .hero-art svg{display:block;width:100%;height:auto}
    .eyebrow{font-size:.7rem;font-weight:800;letter-spacing:1.8px;color:var(--cyan);text-transform:uppercase}
    .hero h1{font-size:clamp(1.8rem,4vw,3rem);margin:.45rem 0;color:#fff;line-height:1.12}
    .hero p{color:#b7c6dc;max-width:900px;margin-bottom:0}
    .panel{padding:19px;border:1px solid var(--line);border-radius:19px;background:linear-gradient(145deg,rgba(20,33,55,.92),rgba(13,22,38,.94));margin-bottom:14px;transition:transform .18s ease,border-color .18s ease,box-shadow .18s ease}
    .panel:hover{transform:translateY(-2px);border-color:rgba(88,229,242,.35);box-shadow:0 12px 35px rgba(0,0,0,.18)}
    .metric-card{padding:17px;border:1px solid var(--line);border-radius:17px;background:linear-gradient(145deg,#172740,#10182a);min-height:100px}
    .metric-card small{color:#9eb0c9;text-transform:uppercase;letter-spacing:.8px;font-weight:700;font-size:.68rem}
    .metric-card strong{display:block;font:700 1.28rem 'Space Grotesk';margin-top:7px;color:#f7fbff;overflow-wrap:anywhere}
    .tag{display:inline-block;padding:5px 10px;border-radius:999px;background:rgba(88,229,242,.1);border:1px solid rgba(88,229,242,.25);color:#7cecf4;font-size:.72rem;font-weight:800}
    .soft-note{color:#9aabc4;font-size:.88rem}
    .topline{padding:0 0 8px;border-bottom:1px solid var(--line);margin-bottom:18px}
    div.st-key-copilot_dock{position:fixed!important;z-index:100!important;right:16px!important;left:auto!important;top:82px!important;width:310px!important;height:calc(100vh - 98px)!important;max-height:calc(100vh - 98px)!important;overflow-y:auto!important;box-sizing:border-box;padding:15px;border:1px solid rgba(108,143,255,.28);border-radius:20px;background:linear-gradient(155deg,rgba(18,28,50,.96),rgba(12,18,34,.96));box-shadow:0 18px 60px rgba(0,0,0,.38);backdrop-filter:blur(18px)}
    .copilot-heading{font:700 1.12rem 'Space Grotesk';color:#f4f7ff}
    .copilot-subtitle{color:#9aabc4;font-size:.78rem}
    .copilot-status{display:flex;align-items:center;gap:7px;color:#a9bad4;font-size:.76rem;padding:8px 10px;border:1px solid var(--line);border-radius:11px;background:rgba(255,255,255,.025)}
    .copilot-orb{width:8px;height:8px;border-radius:50%;background:#f4bd61;box-shadow:0 0 12px rgba(244,189,97,.7)}
    .copilot-orb-ready{background:#55e6b4;box-shadow:0 0 12px rgba(85,230,180,.7)}
    .copilot-disclosure{font-size:.72rem;color:#8ea0bc;line-height:1.45}
    .st-key-copilot_dock [data-testid="stChatMessage"]{padding:.55rem .65rem;border-radius:13px;background:rgba(255,255,255,.035)}
    .st-key-copilot_dock textarea{min-height:78px!important}
    div.stButton>button,div.stDownloadButton>button,div.stFormSubmitButton>button{border:1px solid rgba(88,229,242,.16);border-radius:11px;background:linear-gradient(110deg,#16aebc,#655be8);color:white;font-weight:800;min-height:2.55rem;transition:transform .18s ease,filter .18s ease}
    div.stButton>button:hover,div.stDownloadButton>button:hover,div.stFormSubmitButton>button:hover{filter:brightness(1.12);transform:translateY(-1px)}
    section[data-testid="stSidebar"] div.stButton>button{width:100%;text-align:left;justify-content:flex-start;background:transparent;border:1px solid transparent;color:#b7c6dc;min-height:2.7rem}
    section[data-testid="stSidebar"] div.stButton>button:hover{background:rgba(88,229,242,.09);border-color:rgba(88,229,242,.18);color:#fff}
    .stTextInput input,.stTextArea textarea,.stSelectbox div[data-baseweb="select"],.stNumberInput input,.stDateInput input{background:#0c1628!important;color:#f4f7ff!important;border:1px solid #2a3b55!important;border-radius:10px!important}
    .stRadio label,.stCheckbox label{color:#dce7f7!important}
    div[data-testid="stMetric"]{background:#121e32;border:1px solid var(--line);padding:12px;border-radius:14px}
    a{color:#67e8f9!important}
    hr{border-color:var(--line)}
    [data-testid="stProgressBar"]>div>div{background:linear-gradient(90deg,#21c7d5,#8b72ff)}
    [data-testid="stTabs"] button{font-weight:700}
    div[data-testid="stExpander"]{border-color:var(--line);border-radius:14px;background:rgba(17,27,46,.56)}
    @media(max-width:1200px){
        [data-testid="stMainBlockContainer"]{padding-right:320px}
        .st-key-copilot_dock{width:286px}
    }
    @media(max-width:1280px){
        [data-testid="stMainBlockContainer"]{padding-right:1rem}
        div.st-key-copilot_dock{position:static!important;left:auto!important;right:auto!important;top:auto!important;width:auto!important;height:auto!important;max-height:none!important;margin:1rem 0!important}
    }
    @media(max-width:760px){
        .hero{padding:21px;border-radius:20px}.panel{padding:15px}
        .hero-with-art{padding-right:21px;min-height:0}.hero-art{display:none}
        section[data-testid="stSidebar"] .block-container{padding:.65rem}
        [data-testid="stHorizontalBlock"]{gap:.55rem}
        .st-key-copilot_dock{padding:13px}
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def get_user(email):
    return conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()


def progress_items(email):
    return {
        row["item"]: bool(row["done"])
        for row in conn.execute(
            "SELECT item,done FROM progress WHERE email=?", (email,)
        ).fetchall()
    }


def save_progress(email, item, complete):
    conn.execute(
        """INSERT INTO progress(email,item,done) VALUES(?,?,?)
        ON CONFLICT(email,item) DO UPDATE SET done=excluded.done""",
        (email, item, int(complete)),
    )
    conn.commit()


def hero(eyebrow, title, subtitle, include_art=False):
    art = ""
    if include_art:
        art = """
        <div class="hero-art" aria-hidden="true">
          <svg viewBox="0 0 240 180" role="img">
            <defs>
              <linearGradient id="cap-top" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0" stop-color="#70f0f4"/><stop offset=".55" stop-color="#6688ff"/>
                <stop offset="1" stop-color="#a779ff"/>
              </linearGradient>
              <linearGradient id="book-side" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stop-color="#b9a1ff"/><stop offset="1" stop-color="#6653d5"/>
              </linearGradient>
            </defs>
            <circle cx="126" cy="85" r="72" fill="#7168ff" opacity=".11"/>
            <circle cx="190" cy="38" r="6" fill="#6cecf1"/>
            <circle cx="42" cy="67" r="4" fill="#9f89ff"/>
            <path d="M52 115h108l-14 38H38z" fill="#132641" stroke="#4776a8" stroke-width="2"/>
            <path d="M52 115h108v12H49z" fill="url(#book-side)"/>
            <path d="M66 98h104l-10 34H54z" fill="#e9f4ff" opacity=".95"/>
            <path d="M66 98h104l-4 10H63z" fill="#75d9ed"/>
            <path d="M83 91 135 63l66 22-55 30z" fill="url(#cap-top)" stroke="#b8f5ff" stroke-width="2"/>
            <path d="m97 101 48 22 45-23v18c-25 20-66 20-94-1z" fill="#5169d8"/>
            <path d="m202 85-2 33" stroke="#f4c96d" stroke-width="3" stroke-linecap="round"/>
            <circle cx="200" cy="121" r="4" fill="#f4c96d"/>
            <path d="m31 147 35-18 44 15-36 19z" fill="#182b49" stroke="#4c6e9a" stroke-width="2"/>
            <path d="m31 147 43 16v10l-43-16z" fill="#7361de"/>
          </svg>
        </div>
        """
    st.markdown(
        f'<section class="hero{" hero-with-art" if include_art else ""}">'
        f'<div class="eyebrow">{escaped(eyebrow)}</div>'
        f"<h1>{escaped(title)}</h1><p>{escaped(subtitle)}</p>{art}</section>",
        unsafe_allow_html=True,
    )


def metric(label, value):
    st.markdown(
        f'<div class="metric-card"><small>{escaped(label)}</small>'
        f"<strong>{escaped(value)}</strong></div>",
        unsafe_allow_html=True,
    )


def pair_for(field_id, key):
    return localize(CAREER_BY_ID[field_id][key])


def display_stage(stage):
    return next(
        (localize(option) for option in EDUCATION_STAGES if option[0] == stage),
        stage,
    )


def profile_field(u):
    interests = [part.strip() for part in (u["interests"] or "").split(",") if part.strip()]
    for career in CAREERS:
        if career["name"][0] in interests:
            return career["id"]
    return "technology"


EDUCATION_STAGES = [
    ("10th Appearing", "10th mein padh rahe hain"),
    ("10th Pass", "10th pass"),
    ("12th Appearing", "12th mein padh rahe hain"),
    ("12th Pass", "12th pass"),
    ("Diploma", "Diploma"),
    ("Undergraduate", "Undergraduate"),
    ("Graduate", "Graduate"),
    ("Postgraduate", "Postgraduate"),
    ("Career switcher", "Career switch kar rahe hain"),
]

NAV_ITEMS = [
    ("dashboard", ":material/home:", ("Home", "Home")),
    ("careers", ":material/explore:", ("Career Paths", "Career Paths")),
    ("skills", ":material/auto_awesome:", ("Skills & Projects", "Skills & Projects")),
    ("resume", ":material/description:", ("Resume Builder", "Resume Builder")),
    ("learning", ":material/menu_book:", ("Learning Hub", "Learning Hub")),
    ("placement", ":material/trending_up:", ("Placement Readiness", "Placement Readiness")),
    ("profile", ":material/verified_user:", ("Merit Profile", "Merit Profile")),
    ("assessment", ":material/psychology:", ("Interest Assessment", "Interest Assessment")),
    ("courses", ":material/school:", ("Course Finder", "Course Finder")),
]
NAV_LABELS = {route: label for route, _icon, label in NAV_ITEMS}


if "language" not in st.session_state:
    st.session_state.language = "Hinglish"
if "language_picker" not in st.session_state:
    st.session_state.language_picker = st.session_state.language
if "user_email" not in st.session_state:
    st.session_state.user_email = None
if "page" not in st.session_state:
    st.session_state.page = "dashboard"


def start_student_session(email, language):
    st.session_state.clear()
    st.session_state.language = language
    st.session_state.language_picker = language
    st.session_state.user_email = email
    st.session_state.page = "dashboard"


current_user = (
    get_user(st.session_state.user_email)
    if st.session_state.user_email
    else None
)
if st.session_state.user_email and current_user is None:
    st.session_state.user_email = None

with st.sidebar:
    st.markdown(
        '<div class="brand">🎓 SLDG</div>'
        '<div class="brand-sub">Student Career Journey</div>',
        unsafe_allow_html=True,
    )
    language = st.selectbox(
        "🌐 " + tx("Interface language", "Interface language"),
        ["Hinglish", "English"],
        index=["Hinglish", "English"].index(st.session_state.language),
        key="language_picker",
    )
    if language != st.session_state.language:
        st.session_state.language = language
        if current_user:
            conn.execute(
                "UPDATE users SET language=? WHERE email=?",
                (language, current_user["email"]),
            )
            conn.commit()
        st.rerun()
    st.divider()

    if current_user:
        st.markdown(
            f"**👋 {escaped(current_user['name'])}**  \n"
            f"🎓 {escaped(display_stage(current_user['stage']))}  \n"
            f"📍 {escaped(current_user['city'])}",
            unsafe_allow_html=True,
        )
        st.caption(tx("YOUR JOURNEY", "TUMHARA JOURNEY"))
        for route, icon, label in NAV_ITEMS[:7]:
            if st.button(
                localize(label),
                key=f"nav_{route}",
                type="primary" if st.session_state.page == route else "secondary",
                icon=icon,
                use_container_width=True,
            ):
                st.session_state.page = route
                st.rerun()
        st.caption(tx("EXPLORE & PLAN", "EXPLORE & PLAN"))
        for route, icon, label in NAV_ITEMS[7:]:
            if st.button(
                localize(label),
                key=f"nav_{route}",
                type="primary" if st.session_state.page == route else "secondary",
                icon=icon,
                use_container_width=True,
            ):
                st.session_state.page = route
                st.rerun()
        completed_count = sum(progress_items(current_user["email"]).values())
        st.divider()
        st.caption(
            tx(
                f"{completed_count} learning and preparation activities completed",
                f"{completed_count} learning aur preparation activities complete",
            )
        )
        if st.button("↪  " + tx("Log out", "Log out"), key="logout", use_container_width=True):
            selected_language = st.session_state.language
            st.session_state.clear()
            st.session_state.language = selected_language
            st.session_state.language_picker = selected_language
            st.session_state.user_email = None
            st.session_state.page = "dashboard"
            st.rerun()
    else:
        st.caption(tx("A guided path from learning to opportunity.", "Learning se opportunity tak guided raasta."))


if not current_user:
    hero(
        tx("STUDENT CAREER JOURNEY", "STUDENT CAREER JOURNEY"),
        tx("A clearer path from learning to opportunity.", "Learning se opportunity tak ek clear raasta."),
        tx(
            "Explore careers, find study options within reach, build real skills and prepare for your first opportunity.",
            "Careers explore karo, apne budget ke study options dekho, real skills banao aur pehli opportunity ke liye taiyar ho.",
        ),
    )
    left, right = st.columns([1.05, 1], gap="large")
    with left:
        st.markdown("### " + tx("One student. One guided journey.", "Ek student. Ek guided journey."))
        features = [
            ("🧭", ("Explore every direction", "Har direction explore karo"),
             ("Discover 14+ career areas and see the skills, courses and next steps for each.",
              "14+ career areas explore karo; har ek ke skills, courses aur next steps dekho.")),
            ("🎓", ("Make informed study choices", "Soch-samajh kar study choice lo"),
             ("Compare course routes and official portals. Fees are clearly marked for verification.",
              "Course routes aur official portals compare karo. Fees ko verify karne ke liye clearly mark kiya hai.")),
            ("📚", ("Learn without barriers", "Bina rukawat seekho"),
             ("Find free learning platforms and keep track of lessons you complete.",
              "Free learning platforms dhoondho aur complete lessons track karo.")),
            ("🚀", ("Build toward placement", "Placement ke liye taiyar ho"),
             ("Practise skills, create a resume, prepare for interviews and track applications.",
              "Skills practise karo, resume banao, interview taiyari karo aur applications track karo.")),
        ]
        for icon, title, description in features:
            st.markdown(
                f'<div class="panel"><h3>{icon} {escaped(localize(title))}</h3>'
                f'<span class="soft-note">{escaped(localize(description))}</span></div>',
                unsafe_allow_html=True,
            )
        st.info(
            tx(
                "Your profile and learning progress are saved on this device in a local database.",
                "Tumhari profile aur learning progress is device ke local database mein save hoti hai.",
            )
        )

    with right:
        login_tab, register_tab = st.tabs(
            [tx("Sign in", "Login"), tx("Create account", "Account banao")]
        )
        with login_tab:
            st.subheader(tx("Welcome back", "Welcome back"))
            with st.form("login_form"):
                email = st.text_input(tx("Email", "Email")).strip().lower()
                password = st.text_input(tx("Password", "Password"), type="password")
                login = st.form_submit_button(
                    tx("Sign in", "Sign in karo"), use_container_width=True
                )
            if login:
                student = get_user(email)
                if (
                    student
                    and verify_password(password, student["salt"], student["password"])
                ):
                    student_language = (
                        student["language"]
                        if student["language"] in ("English", "Hinglish")
                        else "English"
                    )
                    start_student_session(email, student_language)
                    st.rerun()
                st.error(tx("Email or password is incorrect.", "Email ya password sahi nahi hai."))
            st.caption(tx("New to SLDG? Create your student account.", "SLDG par naye ho? Student account banao."))

        with register_tab:
            st.subheader(tx("Create your student profile", "Apni student profile banao"))
            with st.form("register_form"):
                name = st.text_input(tx("Full name", "Poora naam"))
                email = st.text_input(tx("Email", "Email")).strip().lower()
                password = st.text_input(tx("Password (at least 8 characters)", "Password (kam se kam 8 characters)"), type="password")
                stage_display = st.selectbox(
                    tx("Current education level", "Abhi ki education"),
                    [localize(stage) for stage in EDUCATION_STAGES],
                )
                city = st.text_input(tx("City / State", "City / State"), placeholder=tx("e.g. Pune, Maharashtra", "jaise Pune, Maharashtra"))
                budget = st.select_slider(
                    tx("Annual study budget (INR)", "Har saal ka study budget (INR)"),
                    options=[10000, 25000, 50000, 75000, 100000, 150000, 200000, 300000, 500000, 1000000],
                    value=50000,
                    format_func=lambda value: f"₹{value:,}",
                )
                interests_display = st.multiselect(
                    tx("Career interests (optional)", "Career interests (optional)"),
                    [localize(career["name"]) for career in CAREERS],
                )
                goal = st.text_input(tx("What would you like to work toward?", "Tum kis goal ki taraf badhna chahte ho?"))
                create_account = st.form_submit_button(
                    tx("Create my account", "Mera account banao"),
                    use_container_width=True,
                )
            if create_account:
                stage = next(
                    stage[0]
                    for stage in EDUCATION_STAGES
                    if localize(stage) == stage_display
                )
                if not name.strip() or not city.strip():
                    st.error(tx("Enter your name and location.", "Apna naam aur location bharo."))
                elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
                    st.error(tx("Enter a valid email address.", "Valid email address bharo."))
                elif len(password) < 8:
                    st.error(tx("Use a password with at least 8 characters.", "Kam se kam 8 characters ka password use karo."))
                elif get_user(email):
                    st.error(tx("An account already exists for this email. Please sign in.", "Is email ka account pehle se hai. Login karo."))
                else:
                    salt = secrets.token_hex(16)
                    interests = ", ".join(
                        career["name"][0]
                        for career in CAREERS
                        if localize(career["name"]) in interests_display
                    )
                    conn.execute(
                        """INSERT INTO users(
                            email,name,password,salt,stage,city,budget,interests,goal,created,language
                        ) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                        (
                            email, name.strip(), hash_password(password, salt), salt,
                            stage, city.strip(), budget, interests, goal.strip(),
                            datetime.now().isoformat(), st.session_state.language,
                        ),
                    )
                    conn.commit()
                    start_student_session(email, st.session_state.language)
                    st.rerun()
    st.stop()


u = get_user(current_user["email"])
page = st.session_state.page
pstate = progress_items(u["email"])


def done_box(item, label):
    old_value = pstate.get(item, False)
    value = st.checkbox(label, value=old_value, key="check_" + re.sub(r"\W", "_", item))
    if value != old_value:
        save_progress(u["email"], item, value)
        st.rerun()


def navigate(route):
    st.session_state.page = route
    st.rerun()


with st.container():
    title_col, search_col, profile_col = st.columns([1.05, 2.5, 1.15], vertical_alignment="center")
    with title_col:
        st.markdown(
            f'<div class="topline"><span class="tag">{escaped(localize(NAV_LABELS[page]))}</span></div>',
            unsafe_allow_html=True,
        )
    with search_col:
        with st.form("global_search"):
            search_input, search_button = st.columns([5, 1], vertical_alignment="center")
            with search_input:
                query = st.text_input(
                    tx("Search careers, courses, skills...", "Careers, courses, skills search karo..."),
                    label_visibility="collapsed",
                    placeholder=tx("Search careers, courses, skills...", "Careers, courses, skills search karo..."),
                )
            with search_button:
                search_submitted = st.form_submit_button("⌕", use_container_width=True)
        if search_submitted:
            lowered = query.strip().lower()
            route_terms = {
                "careers": ("career", "field", "role", "profession", "career path"),
                "assessment": ("test", "assessment", "interest", "strength"),
                "courses": ("course", "college", "university", "budget", "admission"),
                "learning": ("learn", "lesson", "youtube", "swayam", "diksha"),
                "skills": ("skill", "project", "weekly goal"),
                "resume": ("resume", "cv", "ats"),
                "placement": ("placement", "job", "interview", "application", "internship"),
                "profile": ("profile", "account", "location"),
            }
            matching_career = next(
                (
                    career for career in CAREERS
                    if career["name"][0].lower() in lowered
                    or career["name"][1].lower() in lowered
                ),
                None,
            )
            matching_route = next(
                (
                    route for route, terms in route_terms.items()
                    if any(term in lowered for term in terms)
                ),
                None,
            )
            if matching_career:
                st.session_state.career_filter = matching_career["id"]
                navigate("careers")
            elif matching_route:
                navigate(matching_route)
            else:
                st.info(tx("No matching section found. Try a career, course, skill or placement keyword.", "Section nahi mila. Career, course, skill ya placement keyword try karo."))
    with profile_col:
        if st.button(
            f"👤 {u['name']}",
            key="top_profile",
            use_container_width=True,
        ):
            navigate("profile")


saved_assessment = conn.execute(
    "SELECT scores,answers,created FROM assessments WHERE email=?", (u["email"],)
).fetchone()
assessment_scores = json.loads(saved_assessment["scores"]) if saved_assessment else {}
assessment_answers = json.loads(saved_assessment["answers"]) if saved_assessment else []


def selected_answer_labels(field_id, answers):
    selected_labels = []
    for question, answer in zip(QUESTIONS, answers):
        if answer == field_id:
            label = next(
                label for choice_id, label in question["choices"]
                if choice_id == answer
            )
            selected_labels.append(localize(label))
    return selected_labels


def chart_scores(scores, title):
    st.subheader(title)
    chart_rows = [
        {
            tx("Career area", "Career area"): pair_for(field_id, "name"),
            tx("Answer alignment", "Tumhare answers se alignment"): score,
        }
        for field_id, score in scores.items()
    ]
    if chart_rows:
        frame = pd.DataFrame(chart_rows).set_index(tx("Career area", "Career area"))
        st.bar_chart(frame.sort_values(tx("Answer alignment", "Tumhare answers se alignment")), horizontal=True)


def render_copilot_dock():
    if "copilot_history" not in st.session_state:
        st.session_state.copilot_history = []
    if "copilot_error" not in st.session_state:
        st.session_state.copilot_error = ""

    setup_status = copilot_setup_status()
    with st.container(key="copilot_dock"):
        st.markdown(
            '<div class="copilot-heading">✦ GitHub Copilot</div>'
            f'<div class="copilot-subtitle">{escaped(tx("Your career chat assistant", "Tumhara career chat assistant"))}</div>',
            unsafe_allow_html=True,
        )
        status_col, refresh_col = st.columns([4, 1], vertical_alignment="center")
        with status_col:
            status_label = {
                "ready": tx("Copilot connection ready", "Copilot connection ready"),
                "sdk_missing": tx("SDK dependency missing", "SDK dependency missing"),
                "cli_missing": tx("Copilot CLI not detected", "Copilot CLI nahi mila"),
                "signin_required": tx("Copilot sign-in required", "Copilot sign-in zaroori hai"),
            }.get(setup_status, tx("Copilot setup needed", "Copilot setup zaroori hai"))
            orb_class = "copilot-orb-ready" if setup_status == "ready" else ""
            st.markdown(
                f'<div class="copilot-status"><span class="copilot-orb {orb_class}"></span>'
                f'{escaped(status_label)}</div>',
                unsafe_allow_html=True,
            )
        with refresh_col:
            if st.button(
                "↻",
                key="copilot_refresh",
                help=tx("Check Copilot setup again", "Copilot setup dobara check karo"),
            ):
                copilot_setup_status.cache_clear()
                st.rerun()

        st.markdown(
            f'<div class="copilot-disclosure">{escaped(tx("Messages are sent to GitHub Copilot only when you press Send. Your saved profile and resume are never attached automatically.", "Message sirf Send dabane par GitHub Copilot ko bheja jata hai. Saved profile aur resume automatic attach nahi hote."))}</div>',
            unsafe_allow_html=True,
        )
        if setup_status != "ready":
            setup_guidance = {
                "sdk_missing": tx(
                    "Install project dependencies with `python -m pip install -r requirements.txt`, then refresh this panel.",
                    "Project dependencies ke liye `python -m pip install -r requirements.txt` chalao, phir panel refresh karo.",
                ),
                "cli_missing": tx(
                    "Install the GitHub Copilot CLI, sign in to your Copilot account, then refresh this panel.",
                    "GitHub Copilot CLI install karke Copilot account se sign in karo, phir panel refresh karo.",
                ),
                "signin_required": tx(
                    "Sign in to GitHub Copilot in the CLI, then refresh this panel.",
                    "CLI mein GitHub Copilot se sign in karo, phir panel refresh karo.",
                ),
            }.get(setup_status, tx("Complete Copilot setup, then refresh this panel.", "Copilot setup complete karke panel refresh karo."))
            st.info(setup_guidance)

        history = st.session_state.copilot_history
        if not history:
            st.markdown(
                f'<div class="panel"><span class="tag">✦ {escaped(tx("Career copilot", "Career copilot"))}</span>'
                f'<p class="soft-note">{escaped(tx("Ask about career choices, study plans, skill-building or interview preparation.", "Career choices, study plans, skill-building ya interview preparation ke baare mein pucho."))}</p></div>',
                unsafe_allow_html=True,
            )
        for message in history:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
        if st.session_state.copilot_error:
            st.error(st.session_state.copilot_error)

        with st.form("copilot_chat_form", clear_on_submit=True):
            prompt = st.text_area(
                tx("Message Copilot", "Copilot ko message"),
                height=78,
                max_chars=4000,
                placeholder=tx(
                    "Ask a career or learning question...",
                    "Career ya learning question pucho...",
                ),
            )
            send_message = st.form_submit_button(
                tx("Send to Copilot", "Copilot ko bhejo"),
                disabled=setup_status != "ready",
                use_container_width=True,
            )
        if send_message:
            if not prompt.strip():
                st.warning(tx("Write a question first.", "Pehle question likho."))
            else:
                history.append({"role": "user", "content": prompt.strip()})
                st.session_state.copilot_history = history[-12:]
                st.session_state.copilot_error = ""
                with st.spinner(tx("Copilot is preparing a response...", "Copilot response taiyar kar raha hai...")):
                    try:
                        answer = generate_copilot_reply(st.session_state.copilot_history)
                    except CopilotAssistantError as error:
                        st.session_state.copilot_error = str(error)
                    else:
                        st.session_state.copilot_history.append(
                            {"role": "assistant", "content": answer}
                        )
                        st.session_state.copilot_history = (
                            st.session_state.copilot_history[-12:]
                        )
                st.rerun()

        quick_actions = st.columns(2)
        for column, label, route, icon in (
            (quick_actions[0], tx("Career paths", "Career paths"), "careers", ":material/explore:"),
            (quick_actions[1], tx("Resume review", "Resume review"), "resume", ":material/description:"),
        ):
            with column:
                if st.button(
                    label,
                    key=f"copilot_quick_{route}",
                    icon=icon,
                    use_container_width=True,
                ):
                    navigate(route)
        if history and st.button(
            tx("Clear chat", "Chat clear karo"),
            key="copilot_clear",
            use_container_width=True,
        ):
            st.session_state.copilot_history = []
            st.session_state.copilot_error = ""
            st.rerun()


if page == "dashboard":
    top_field = (
        max(assessment_scores, key=assessment_scores.get)
        if assessment_scores
        else None
    )
    hero(
        tx("YOUR CAREER COMMAND CENTRE", "TUMHARA CAREER COMMAND CENTRE"),
        tx(f"Welcome back, {u['name']}.", f"Welcome back, {u['name']}."),
        tx(
            "Small, consistent steps can take you from classroom learning to a confident first opportunity.",
            "Chhote, regular steps tumhe classroom learning se confident pehli opportunity tak le jaate hain.",
        ),
        include_art=True,
    )
    stats = st.columns(4)
    with stats[0]:
        metric(tx("Annual study budget", "Har saal ka study budget"), f"₹{u['budget']:,}")
    with stats[1]:
        metric(tx("Education level", "Education level"), display_stage(u["stage"]))
    with stats[2]:
        metric(
            tx("Top interest", "Top interest"),
            pair_for(top_field, "name") if top_field else tx("Take the test", "Test do"),
        )
    with stats[3]:
        metric(tx("Activities completed", "Complete activities"), str(sum(pstate.values())))

    st.markdown("### " + tx("Your next best steps", "Tumhare agle best steps"))
    next_steps = [
        ("◉", tx("Discover your interests", "Apne interests jaano"), "assessment", tx("A short assessment suggests areas to explore.", "Short assessment explore karne ke areas suggest karta hai.")),
        ("▤", tx("Explore course options", "Course options dekho"), "courses", tx("Compare learning routes and verify current fees.", "Learning routes compare karo aur current fees verify karo.")),
        ("▶", tx("Start a free lesson", "Free lesson shuru karo"), "learning", tx("Choose a resource and save your learning progress.", "Resource chuno aur learning progress save karo.")),
        ("▧", tx("Prepare your resume", "Resume taiyar karo"), "resume", tx("Create a draft or get a role-specific advisory review.", "Draft banao ya role-specific advisory review lo.")),
    ]
    cards = st.columns(4)
    for column, (icon, title, route, description) in zip(cards, next_steps):
        with column:
            st.markdown(
                f'<div class="panel"><h3>{icon} {escaped(title)}</h3>'
                f'<span class="soft-note">{escaped(description)}</span></div>',
                unsafe_allow_html=True,
            )
            if st.button(tx("Open section →", "Section kholo →"), key=f"quick_{route}", use_container_width=True):
                navigate(route)

    left, right = st.columns([1.25, 1])
    with left:
        st.markdown("### " + tx("Career areas to explore", "Explore karne ke career areas"))
        for start in range(0, len(CAREERS), 2):
            row = st.columns(2)
            for column, career in zip(row, CAREERS[start:start + 2]):
                with column:
                    st.markdown(
                        f'<div class="panel"><span class="tag">{career["icon"]} {escaped(localize(career["name"]))}</span>'
                        f'<p class="soft-note">{escaped(localize(career["description"]))}</p></div>',
                        unsafe_allow_html=True,
                    )
                    if st.button(tx("Explore", "Explore karo"), key=f"career_card_{career['id']}", use_container_width=True):
                        st.session_state.career_filter = career["id"]
                        navigate("careers")
    with right:
        st.markdown("### " + tx("Your journey snapshot", "Tumhari journey snapshot"))
        placement_tasks = sum(len(tasks) for _, _, tasks in PLACEMENT_STAGES)
        placement_done = sum(
            pstate.get("placement:" + task[0], False)
            for _en, _hi, tasks in PLACEMENT_STAGES
            for task in tasks
        )
        lesson_total = len(LEARNING_RESOURCES)
        lesson_done = sum(
            pstate.get("lesson:" + resource["name"][0], False)
            for resource in LEARNING_RESOURCES
        )
        st.markdown("**" + tx("Placement checklist", "Placement checklist") + f" · {placement_done}/{placement_tasks}")
        st.progress(placement_done / placement_tasks)
        st.markdown("**" + tx("Learning resources completed", "Complete learning resources") + f" · {lesson_done}/{lesson_total}")
        st.progress(lesson_done / lesson_total)
        if assessment_scores:
            chart_scores(
                dict(sorted(assessment_scores.items(), key=lambda item: item[1], reverse=True)[:5]),
                tx("Your interest snapshot", "Tumhari interest snapshot"),
            )
        else:
            st.markdown(
                f'<div class="panel"><h3>✨ {escaped(tx("A note for your journey", "Tumhari journey ke liye ek baat"))}</h3>'
                f'<p>{escaped(tx("You do not need to have everything figured out today. Stay curious, ask questions and keep evidence of what you learn.", "Aaj hi sab kuch decide karna zaroori nahi. Curious raho, questions pucho aur apni learning ka proof sambhalo."))}</p></div>',
                unsafe_allow_html=True,
            )
    featured = next(
        resource for resource in LEARNING_RESOURCES if resource["name"][0] == "SWAYAM"
    )
    st.markdown(
        f'<div class="panel"><span class="tag">▶ {escaped(localize(featured["name"]))}</span>'
        f'<h3>{escaped(tx("Featured learning platform", "Featured learning platform"))}</h3>'
        f'<p class="soft-note">{escaped(tx("Explore courses through the official platform; check eligibility and certificate terms on each course page.", "Official platform par courses dekho; har course page par eligibility aur certificate terms check karo."))}</p>'
        f'<a href="{featured["url"]}" target="_blank" rel="noopener noreferrer">{escaped(tx("Open official platform", "Official platform kholo"))} ↗</a></div>',
        unsafe_allow_html=True,
    )


elif page == "careers":
    hero(
        tx("CAREER EXPLORER", "CAREER EXPLORER"),
        tx("Many paths. Start with what matters to you.", "Kai raaste. Apne interests se shuru karo."),
        tx(
            "Explore roles, common preparation routes, skills and possible next steps. Eligibility varies; always verify the official programme and recruiting rules.",
            "Roles, preparation routes, skills aur next steps explore karo. Eligibility alag hoti hai; official programme aur recruitment rules verify karo.",
        ),
    )
    ids = [career["id"] for career in CAREERS]
    saved_id = st.session_state.get("career_filter", profile_field(u))
    selected_id = st.selectbox(
        tx("Choose a career area", "Career area chuno"),
        ids,
        index=ids.index(saved_id) if saved_id in ids else 0,
        format_func=lambda career_id: f'{CAREER_BY_ID[career_id]["icon"]} {localize(CAREER_BY_ID[career_id]["name"])}',
    )
    st.session_state.career_filter = selected_id
    career = CAREER_BY_ID[selected_id]
    st.markdown(
        f'<div class="panel"><span class="tag">{career["icon"]} {escaped(localize(career["name"]))}</span>'
        f'<h2>{escaped(localize(career["description"]))}</h2>'
        f'<p><b>{escaped(tx("Roles to explore", "Explore karne wale roles"))}:</b> {escaped(localize(career["roles"]))}</p>'
        f'<p><b>{escaped(tx("Preparation & eligibility", "Preparation aur eligibility"))}:</b> {escaped(localize(career["eligibility"]))}</p>'
        f'<p><b>{escaped(tx("Common courses", "Common courses"))}:</b> {escaped(localize(career["courses"]))}</p>'
        f'<p><b>{escaped(tx("Possible opportunities", "Possible opportunities"))}:</b> {escaped(localize(career["opportunities"]))}</p></div>',
        unsafe_allow_html=True,
    )
    left, right = st.columns(2)
    with left:
        st.markdown("### " + tx("Skills to build", "Build karne wale skills"))
        for skill in career["skills"]:
            st.markdown(f"- {escaped(localize(skill))}")
        st.markdown("### " + tx("Useful technical foundations", "Useful technical foundations"))
        for skill in career["technical"]:
            st.markdown(f"- {escaped(localize(skill))}")
    with right:
        st.markdown("### " + tx("Project / portfolio idea", "Project / portfolio idea"))
        st.markdown(f'<div class="panel">{escaped(localize(career["project"]))}</div>', unsafe_allow_html=True)
        st.markdown("### " + tx("Official starting point", "Official starting point"))
        related = [path for path in PATHWAYS if path["field"] == selected_id]
        if related:
            for pathway in related:
                st.markdown(
                    f'<div class="panel"><b>{escaped(localize(pathway["course"]))}</b>'
                    f'<p class="soft-note">{escaped(localize(pathway["duration"]))}</p>'
                    f'<a href="{pathway["url"]}" target="_blank" rel="noopener noreferrer">{escaped(tx("Open official information", "Official information kholo"))} ↗</a></div>',
                    unsafe_allow_html=True,
                )
        else:
            st.caption(tx("No course link is listed for this area yet.", "Is area ke liye course link abhi listed nahi hai."))
        if st.button(tx("Find related courses →", "Related courses dekho →"), key="career_to_courses"):
            navigate("courses")

    st.markdown("### " + tx("All career areas", "Saare career areas"))
    for start in range(0, len(CAREERS), 3):
        columns = st.columns(3)
        for column, item in zip(columns, CAREERS[start:start + 3]):
            with column:
                st.markdown(
                    f'<div class="panel"><span class="tag">{item["icon"]} {escaped(localize(item["name"]))}</span>'
                    f'<p class="soft-note">{escaped(localize(item["roles"]))}</p></div>',
                    unsafe_allow_html=True,
                )


elif page == "assessment":
    hero(
        tx("CAREER INTEREST CHECK-IN", "CAREER INTEREST CHECK-IN"),
        tx("Notice the work that draws you in.", "Jis kaam mein interest aaye, us par dhyan do."),
        tx(
            "Choose one response for each situation. Scores show how your answers align with areas to explore; they are not a diagnosis or a promise of career success.",
            "Har situation ke liye ek response chuno. Scores batate hain tumhare answers kin areas se align karte hain; yeh diagnosis ya career success ka promise nahi.",
        ),
    )
    with st.form("interest_assessment"):
        answer_ids = []
        for index, question in enumerate(QUESTIONS):
            labels = [localize(label) for _field_id, label in question["choices"]]
            chosen_label = st.radio(
                f"{index + 1}. {localize(question['prompt'])}",
                labels,
                key=f"interest_question_{index}",
            )
            selected_index = labels.index(chosen_label)
            answer_ids.append(question["choices"][selected_index][0])
        submit_assessment = st.form_submit_button(
            tx("Show my interest map", "Mera interest map dekho"),
            use_container_width=True,
        )
    if submit_assessment:
        scores, selected_counts = score_assessment(answer_ids, QUESTIONS)
        conn.execute(
            """INSERT INTO assessments(email,scores,answers,created) VALUES(?,?,?,?)
            ON CONFLICT(email) DO UPDATE SET
                scores=excluded.scores,answers=excluded.answers,created=excluded.created""",
            (
                u["email"], json.dumps(scores), json.dumps(answer_ids),
                datetime.now().isoformat(),
            ),
        )
        conn.commit()
        saved_assessment = conn.execute(
            "SELECT scores,answers,created FROM assessments WHERE email=?",
            (u["email"],),
        ).fetchone()
        assessment_scores = json.loads(saved_assessment["scores"])
        assessment_answers = json.loads(saved_assessment["answers"])

    if assessment_scores:
        chart_scores(
            dict(sorted(assessment_scores.items(), key=lambda item: item[1], reverse=True)),
            tx("Career-area answer alignment", "Career-area answer alignment"),
        )
        ranked_ids = sorted(
            assessment_scores,
            key=lambda field_id: assessment_scores[field_id],
            reverse=True,
        )
        answer_counts = {}
        for field_id in assessment_answers:
            answer_counts[field_id] = answer_counts.get(field_id, 0) + 1
        st.markdown("### " + tx("Your strongest areas to explore", "Explore karne ke strongest areas"))
        for rank, field_id in enumerate(ranked_ids[:3], start=1):
            career = CAREER_BY_ID[field_id]
            count = answer_counts.get(field_id, 0)
            evidence = selected_answer_labels(field_id, assessment_answers)
            evidence_text = ", ".join(evidence) if count else tx("No direct selections this time", "Is baar direct selection nahi")
            st.markdown(
                f'<div class="panel"><span class="tag">#{rank} · {assessment_scores[field_id]}% {escaped(tx("answer alignment", "answer alignment"))}</span>'
                f'<h3>{career["icon"]} {escaped(localize(career["name"]))}</h3>'
                f'<p>{escaped(localize(career["description"]))}</p>'
                f'<p class="soft-note"><b>{escaped(tx("Why it appears", "Yeh kyun suggest hua"))}:</b> {escaped(tx(f"Your selected responses aligned with this area {count} time(s): {evidence_text}.", f"Tumhare selected responses is area se {count} baar align hue: {evidence_text}."))}</p>'
                f'<p class="soft-note"><b>{escaped(tx("Alternative directions", "Alternative directions"))}:</b> {escaped(localize(career["roles"]))}</p></div>',
                unsafe_allow_html=True,
            )
        st.info(
            tx(
                "This is an exploratory interest activity, not a scientifically validated assessment. Consider your circumstances and speak with a trusted teacher or qualified career counsellor before making major decisions.",
                "Yeh exploratory interest activity hai, scientifically validated assessment nahi. Bade decisions se pehle apni situation samjho aur trusted teacher ya qualified career counsellor se baat karo.",
            )
        )


elif page == "courses":
    hero(
        tx("COURSE & INSTITUTION FINDER", "COURSE AUR INSTITUTION FINDER"),
        tx("Compare routes before you commit.", "Decision se pehle routes compare karo."),
        tx(
            "Use your location, education level, field and annual budget to organise options. Current fee amounts are not verified here; never assume a course is affordable until you confirm its official fee and aid.",
            "Location, education level, field aur annual budget se options organise karo. Current fees yahan verify nahi hain; official fee aur aid confirm kiye bina affordability assume mat karo.",
        ),
    )
    filter_columns = st.columns(4)
    field_ids = ["all"] + [career["id"] for career in CAREERS]
    with filter_columns[0]:
        selected_field = st.selectbox(
            tx("Preferred field", "Preferred field"),
            field_ids,
            index=field_ids.index(st.session_state.get("career_filter", "all"))
            if st.session_state.get("career_filter", "all") in field_ids
            else 0,
            format_func=lambda field_id: tx("All fields", "Saare fields")
            if field_id == "all"
            else localize(CAREER_BY_ID[field_id]["name"]),
        )
    with filter_columns[1]:
        selected_stage_display = st.selectbox(
            tx("Your education level", "Tumhari education level"),
            [localize(stage) for stage in EDUCATION_STAGES],
            index=next(
                (index for index, stage in enumerate(EDUCATION_STAGES) if stage[0] == u["stage"]),
                0,
            ),
        )
    with filter_columns[2]:
        location_query = st.text_input(
            tx("Preferred location", "Preferred location"),
            value=u["city"],
        )
    with filter_columns[3]:
        budget_filter = st.number_input(
            tx("Annual budget (INR)", "Har saal ka budget (INR)"),
            min_value=0,
            max_value=10000000,
            value=int(u["budget"]),
            step=5000,
        )

    selected_stage = next(
        stage[0]
        for stage in EDUCATION_STAGES
        if localize(stage) == selected_stage_display
    )
    st.markdown(
        f'<div class="panel"><span class="tag">{escaped(tx("Planning context", "Planning context"))}</span>'
        f'<p><b>{escaped(tx("Education", "Education"))}:</b> {escaped(selected_stage)}'
        f' &nbsp; <b>{escaped(tx("Location", "Location"))}:</b> {escaped(location_query or tx("Not specified", "Nahi bataya"))}'
        f' &nbsp; <b>{escaped(tx("Annual budget", "Har saal ka budget"))}:</b> ₹{budget_filter:,.0f}</p>'
        f'<p class="soft-note">{escaped(tx("The budget is a planning input only; SLDG does not verify current tuition amounts. For a tighter budget, compare public and open-study routes first, then confirm tuition, hostel, exam, travel, equipment costs and aid directly with the institution.", "Budget sirf planning input hai; SLDG current tuition verify nahi karta. Budget limited ho to public aur open-study routes pehle compare karo, phir tuition, hostel, exam, travel, equipment aur aid institution se confirm karo."))}</p></div>',
        unsafe_allow_html=True,
    )
    matched_pathways = [
        pathway for pathway in PATHWAYS
        if selected_field == "all" or pathway["field"] == selected_field
    ]
    st.markdown("### " + tx("Course pathways", "Course pathways"))
    if selected_field == "all":
        st.caption(tx("Select a field to narrow these pathways. Durations and eligibility are typical guidance and must be checked against the current official notice.", "Pathways narrow karne ke liye field chuno. Duration aur eligibility aam guidance hain; current official notice se verify karo."))
    for pathway in matched_pathways:
        career = CAREER_BY_ID[pathway["field"]]
        st.markdown(
            f'<div class="panel"><span class="tag">{career["icon"]} {escaped(localize(career["name"]))}</span>'
            f'<h3>{escaped(localize(pathway["course"]))}</h3>'
            f'<p><b>{escaped(tx("Typical duration", "Aam duration"))}:</b> {escaped(localize(pathway["duration"]))}</p>'
            f'<p><b>{escaped(tx("Eligibility to verify", "Verify karne wali eligibility"))}:</b> {escaped(localize(pathway["eligibility"]))}</p>'
            f'<p><b>{escaped(tx("Fees / scholarships", "Fees / scholarships"))}:</b> {escaped(tx("Current course fees are not verified. Check the official prospectus and scholarship eligibility before deciding.", "Current course fees verify nahi hain. Decision se pehle official prospectus aur scholarship eligibility check karo."))}</p>'
            f'<a href="{pathway["url"]}" target="_blank" rel="noopener noreferrer">{escaped(tx("Official admission / information portal", "Official admission / information portal"))} ↗</a></div>',
            unsafe_allow_html=True,
        )

    st.markdown("### " + tx("Institution discovery", "Institution discovery"))
    model_filter = st.selectbox(
        tx("Study model", "Study model"),
        [
            tx("All models", "Saare models"),
            tx("Public", "Public"),
            tx("Open / distance", "Open / distance"),
            tx("Private", "Private"),
        ],
    )
    matching_institutions = []
    for institution in INSTITUTIONS:
        model_name = institution["model"][0].lower()
        if model_filter == tx("Public", "Public") and "public" not in model_name:
            continue
        if model_filter == tx("Open / distance", "Open / distance") and not any(
            marker in model_name for marker in ("open", "distance")
        ):
            continue
        if model_filter == tx("Private", "Private") and "private" not in model_name:
            continue
        matching_institutions.append(institution)
    if location_query.strip():
        local_matches = [
            institution for institution in matching_institutions
            if institution["location"] != "India"
            and location_query.strip().lower() in institution["location"].lower()
        ]
        if local_matches:
            local_ids = {institution["name"] for institution in local_matches}
            matching_institutions = local_matches + [
                institution for institution in matching_institutions
                if institution["name"] not in local_ids
            ]
        else:
            st.info(
                tx(
                    "No specific local institution is confirmed in this starter list. General public, open and private options are still shown below; verify the campus, course availability and total cost on each official site.",
                    "Is starter list mein koi specific local institute confirm nahi hai. General public, open aur private options neeche dikh rahe hain; campus, course availability aur total cost official site par verify karo.",
                )
            )
    if not matching_institutions:
        st.caption(tx("No matching institution entry. Try another study model.", "Matching institute nahi mila. Doosra study model try karo."))
    for institution in matching_institutions:
        st.markdown(
            f'<div class="panel"><span class="tag">{escaped(localize(institution["model"]))}</span>'
            f'<h3>{escaped(institution["name"])}</h3>'
            f'<p class="soft-note">{escaped(tx("Location", "Location"))}: {escaped(institution["location"])}</p>'
            f'<p>{escaped(tx("This is an official starting point, not a guarantee that your selected course is available. Verify the current course catalogue, fees, scholarships and recognition on the official site.", "Yeh official starting point hai; selected course available hone ki guarantee nahi. Current course catalogue, fees, scholarships aur recognition official site par verify karo."))}</p>'
            f'<a href="{institution["url"]}" target="_blank" rel="noopener noreferrer">{escaped(tx("Open official institution website", "Official institution website kholo"))} ↗</a></div>',
            unsafe_allow_html=True,
        )
    st.markdown("### " + tx("Scholarship & financial-support checks", "Scholarship aur financial-support checks"))
    scholarships = [
        ("National Scholarship Portal", "https://scholarships.gov.in/"),
        ("Ministry of Education", "https://www.education.gov.in/"),
    ]
    for name, url in scholarships:
        st.markdown(
            f'<div class="panel"><b>{escaped(name)}</b><p class="soft-note">{escaped(tx("Check current eligibility, deadlines and official scheme terms.", "Current eligibility, deadlines aur official scheme terms check karo."))}</p>'
            f'<a href="{url}" target="_blank" rel="noopener noreferrer">{escaped(tx("Open official portal", "Official portal kholo"))} ↗</a></div>',
            unsafe_allow_html=True,
        )


elif page == "learning":
    hero(
        tx("LEARNING HUB", "LEARNING HUB"),
        tx("Build a skill with open learning resources.", "Open learning resources se skill banao."),
        tx(
            "YouTube links open search results, not SLDG-hosted courses. We also link official learning platforms; check the course language, prerequisites and any certificate terms.",
            "YouTube links search results kholte hain, SLDG-hosted courses nahi. Official learning platforms bhi diye hain; course ki language, prerequisites aur certificate terms check karo.",
        ),
    )
    learning_filters = st.columns(2)
    with learning_filters[0]:
        learning_field = st.selectbox(
            tx("Browse by career area", "Career area se browse karo"),
            ["all"] + [career["id"] for career in CAREERS],
            format_func=lambda field_id: tx("All areas", "Saare areas")
            if field_id == "all"
            else localize(CAREER_BY_ID[field_id]["name"]),
        )
    with learning_filters[1]:
        learning_level = st.selectbox(
            tx("Skill level", "Skill level"),
            [
                tx("All levels", "Saare levels"),
                tx("Beginner", "Beginner"),
                tx("Intermediate", "Intermediate"),
            ],
        )
    resources = [
        resource for resource in LEARNING_RESOURCES
        if (
            learning_field == "all"
            or resource["field"] in (learning_field, "all")
        )
        and (
            learning_level == tx("All levels", "Saare levels")
            or localize(resource["level"]).lower().startswith(learning_level.lower())
        )
    ]
    for resource in resources:
        name = localize(resource["name"])
        level = localize(resource["level"])
        field_name = (
            tx("Open to all fields", "Saare fields ke liye")
            if resource["field"] == "all"
            else pair_for(resource["field"], "name")
        )
        with st.container():
            st.markdown(
                f'<div class="panel"><span class="tag">▶ {escaped(level)}</span>'
                f'<h3>{escaped(name)}</h3><p class="soft-note">{escaped(field_name)}</p>'
                f'<a href="{resource["url"]}" target="_blank" rel="noopener noreferrer">{escaped(tx("Open learning resource", "Learning resource kholo"))} ↗</a></div>',
                unsafe_allow_html=True,
            )
            done_box(
                "lesson:" + resource["name"][0],
                tx("Mark this resource complete", "Is resource ko complete mark karo"),
            )
    st.markdown("### " + tx("Your learning progress", "Tumhari learning progress"))
    done_lessons = sum(
        pstate.get("lesson:" + resource["name"][0], False)
        for resource in LEARNING_RESOURCES
    )
    st.progress(done_lessons / max(len(LEARNING_RESOURCES), 1))
    st.caption(tx(f"{done_lessons} of {len(LEARNING_RESOURCES)} resources marked complete.", f"{len(LEARNING_RESOURCES)} mein se {done_lessons} resources complete mark hue."))
    st.warning(
        tx(
            "Free or low-cost access does not guarantee a certificate or a job. Review course quality and never pay an unverified provider.",
            "Free ya low-cost access se certificate ya job guarantee nahi hoti. Course quality check karo aur unverified provider ko paise mat do.",
        )
    )


elif page == "skills":
    hero(
        tx("SKILLS & PROJECT STUDIO", "SKILLS AUR PROJECT STUDIO"),
        tx("Practise consistently. Keep proof of your progress.", "Regular practise karo. Progress ka proof rakho."),
        tx(
            "Choose a career track to see relevant technical foundations. Soft skills, weekly goals and project checklists are saved to your account.",
            "Relevant technical foundations ke liye career track chuno. Soft skills, weekly goals aur project checklists account mein save hote hain.",
        ),
    )
    career_ids = [career["id"] for career in CAREERS]
    preferred = profile_field(u)
    selected_track = st.selectbox(
        tx("Technical skill track", "Technical skill track"),
        career_ids,
        index=career_ids.index(preferred),
        format_func=lambda field_id: localize(CAREER_BY_ID[field_id]["name"]),
    )
    selected_career = CAREER_BY_ID[selected_track]
    left, right = st.columns(2)
    with left:
        st.markdown("### " + tx("Soft skills", "Soft skills"))
        for english, hinglish in SOFT_SKILLS:
            done_box("skill:soft:" + english, tx(english, hinglish))
    with right:
        st.markdown("### " + tx("Career-specific technical skills", "Career-specific technical skills"))
        for skill in selected_career["technical"]:
            done_box(
                "skill:" + selected_track + ":" + skill[0],
                localize(skill),
            )

    st.markdown("### " + tx("This week's learning goal", "Is hafte ka learning goal"))
    today = date.today()
    week_start = (today - timedelta(days=today.weekday())).isoformat()
    saved_goal = conn.execute(
        "SELECT target,completed FROM weekly_goals WHERE email=? AND week_start=?",
        (u["email"], week_start),
    ).fetchone()
    with st.form("weekly_goal_form"):
        weekly_target = st.text_input(
            tx("A small goal for this week", "Is hafte ka chhota goal"),
            value=saved_goal["target"] if saved_goal else "",
            placeholder=tx("e.g. practise Excel for 3 sessions", "jaise 3 sessions Excel practise karna"),
        )
        save_goal = st.form_submit_button(
            tx("Save this week's goal", "Is hafte ka goal save karo")
        )
    if save_goal:
        if not weekly_target.strip():
            st.error(tx("Write a specific weekly goal first.", "Pehle ek specific weekly goal likho."))
        else:
            conn.execute(
                """INSERT INTO weekly_goals(email,week_start,target,completed) VALUES(?,?,?,0)
                ON CONFLICT(email,week_start) DO UPDATE SET target=excluded.target""",
                (u["email"], week_start, weekly_target.strip()),
            )
            conn.commit()
            st.rerun()
    if saved_goal:
        goal_done = st.checkbox(
            tx("I completed this week's goal", "Maine is hafte ka goal complete kiya"),
            value=bool(saved_goal["completed"]),
            key="weekly_goal_completed",
        )
        if goal_done != bool(saved_goal["completed"]):
            conn.execute(
                "UPDATE weekly_goals SET completed=? WHERE email=? AND week_start=?",
                (int(goal_done), u["email"], week_start),
            )
            conn.commit()
            st.rerun()
        st.progress(1.0 if saved_goal["completed"] else 0.0)

    st.markdown("### " + tx("Practical project & portfolio ideas", "Practical project aur portfolio ideas"))
    st.markdown(
        f'<div class="panel"><span class="tag">{selected_career["icon"]} {escaped(localize(selected_career["name"]))}</span>'
        f'<p>{escaped(localize(selected_career["project"]))}</p>'
        f'<p class="soft-note">{escaped(tx("Add the goal, your steps, a result and what you learned to a simple portfolio note.", "Goal, apne steps, result aur kya seekha—simple portfolio note mein likho."))}</p></div>',
        unsafe_allow_html=True,
    )
    done_box("project:" + selected_track, tx("I completed or documented this project", "Maine yeh project complete ya document kiya"))
    with st.expander(tx("More project ideas by field", "Field ke hisaab se aur project ideas")):
        for career in CAREERS:
            st.markdown(f"**{career['icon']} {localize(career['name'])}:** {localize(career['project'])}")


elif page == "resume":
    hero(
        tx("RESUME STUDIO", "RESUME STUDIO"),
        tx("Create a clear draft and review it with care.", "Clear draft banao aur dhyan se review karo."),
        tx(
            "The checklist extracts selectable text from PDF, DOCX and TXT and compares it with a target job description. It is an advisory checker—not an employer's actual ATS or a hiring prediction.",
            "Checklist PDF, DOCX aur TXT se selectable text nikalti hai aur target job description se compare karti hai. Yeh advisory checker hai—employer ka actual ATS ya hiring prediction nahi.",
        ),
    )
    builder_tab, review_tab = st.tabs(
        [tx("Resume builder", "Resume builder"), tx("Resume review", "Resume review")]
    )
    with builder_tab:
        st.markdown("### " + tx("Build a simple, editable resume draft", "Simple, editable resume draft banao"))
        with st.form("resume_builder_form"):
            resume_name = st.text_input(tx("Full name", "Poora naam"), value=u["name"])
            resume_contact = st.text_input(tx("Email / phone", "Email / phone"), value=u["email"])
            resume_location = st.text_input(tx("City / State", "City / State"), value=u["city"])
            resume_summary = st.text_area(tx("Short profile / objective", "Short profile / objective"), height=90)
            resume_education = st.text_area(tx("Education and dates", "Education aur dates"), height=100)
            resume_skills = st.text_area(tx("Relevant skills", "Relevant skills"), height=90)
            resume_projects = st.text_area(tx("Projects / experience", "Projects / experience"), height=120)
            resume_certificates = st.text_area(tx("Certificates / achievements (optional)", "Certificates / achievements (optional)"), height=80)
            build_resume = st.form_submit_button(tx("Create resume draft", "Resume draft banao"))
        if build_resume:
            if not resume_name.strip() or not resume_contact.strip():
                st.error(tx("Add your name and at least one contact detail.", "Apna naam aur kam se kam ek contact detail likho."))
            else:
                sections = [
                    (tx("PROFILE", "PROFILE"), resume_summary),
                    (tx("EDUCATION", "EDUCATION"), resume_education),
                    (tx("SKILLS", "SKILLS"), resume_skills),
                    (tx("PROJECTS & EXPERIENCE", "PROJECTS AUR EXPERIENCE"), resume_projects),
                    (tx("CERTIFICATES & ACHIEVEMENTS", "CERTIFICATES AUR ACHIEVEMENTS"), resume_certificates),
                ]
                draft = f"{resume_name.strip()}\n{resume_contact.strip()} | {resume_location.strip()}\n\n"
                draft += "\n\n".join(
                    f"{heading}\n{content.strip()}"
                    for heading, content in sections
                    if content.strip()
                )
                st.session_state.resume_draft = draft
                st.success(tx("Draft created. Review every detail before sharing it.", "Draft ban gaya. Share karne se pehle har detail review karo."))
        if st.session_state.get("resume_draft"):
            st.text_area(
                tx("Editable draft preview", "Editable draft preview"),
                value=st.session_state.resume_draft,
                height=320,
                key="resume_draft_preview",
            )
            st.download_button(
                tx("Download as TXT", "TXT ke roop mein download karo"),
                st.session_state.resume_draft,
                file_name="sldg_resume_draft.txt",
                mime="text/plain",
            )
            st.caption(tx("The draft is stored in this browser session only; download it somewhere private.", "Draft sirf is browser session mein hai; ise private jagah download karo."))

    with review_tab:
        resume_file = st.file_uploader(
            tx("Upload resume (PDF, DOCX or TXT; up to 10 MB)", "Resume upload karo (PDF, DOCX ya TXT; 10 MB tak)"),
            type=["pdf", "docx", "txt"],
            max_upload_size=10,
            key="resume_upload",
        )
        resume_bytes = resume_file.getvalue() if resume_file else None
        job_description = st.text_area(
            tx("Target job description (optional)", "Target job description (optional)"),
            height=150,
        )
        resume_signature = (
            (
                resume_file.name,
                hashlib.sha256(resume_bytes).hexdigest(),
                job_description,
            )
            if resume_file and resume_bytes is not None
            else None
        )
        if st.button(tx("Review resume", "Resume review karo"), use_container_width=True):
            if not resume_file:
                st.warning(tx("Upload a resume first.", "Pehle resume upload karo."))
            elif len(resume_bytes) > 10 * 1024 * 1024:
                st.error(
                    tx(
                        "The selected file exceeds the 10 MB limit.",
                        "Selected file 10 MB limit se badi hai.",
                    )
                )
            else:
                try:
                    text = extract_resume(resume_file.name, resume_bytes)
                except (PdfReadError, PackageNotFoundError, BadZipFile, OSError, UnicodeError, ValueError) as error:
                    st.error(tx(f"Could not read this file: {error}", f"Yeh file read nahi hui: {error}"))
                else:
                    if not text.strip():
                        st.error(tx("No selectable text was found. Scanned PDFs need OCR before review.", "Selectable text nahi mila. Scanned PDF ko review se pehle OCR chahiye."))
                    else:
                        st.session_state.resume_report = analyze_resume(
                            text, job_description
                        )
                        st.session_state.resume_report_signature = resume_signature
        report = (
            st.session_state.get("resume_report")
            if st.session_state.get("resume_report_signature") == resume_signature
            else None
        )
        if report:
            report_columns = st.columns(4)
            with report_columns[0]:
                metric(tx("Advisory score", "Advisory score"), f'{report["score"]}/100')
            with report_columns[1]:
                metric(tx("Words extracted", "Extracted words"), str(report["word_count"]))
            with report_columns[2]:
                metric(tx("Sections present", "Maujood sections"), f'{sum(report["sections"].values())}/{len(report["sections"])}')
            with report_columns[3]:
                metric(tx("Job terms matched", "Matched job terms"), f'{len(report["matched_terms"])}/{len(report["matched_terms"]) + len(report["missing_terms"])}' if report["keyword_ratio"] is not None else tx("No job description", "Job description nahi"))
            st.progress(report["score"] / 100)
            st.markdown("### " + tx("Structure checks", "Structure checks"))
            for section, present in report["sections"].items():
                label = {
                    "Contact details": tx("Contact details", "Contact details"),
                    "Summary / objective": tx("Summary / objective", "Summary / objective"),
                    "Education": tx("Education", "Education"),
                    "Experience / internship": tx("Experience / internship", "Experience / internship"),
                    "Skills": tx("Skills", "Skills"),
                    "Projects": tx("Projects", "Projects"),
                    "Certifications": tx("Certifications", "Certifications"),
                }[section]
                st.write(("✅ " if present else "⚠️ ") + label)
            if report["matched_terms"]:
                st.markdown("**" + tx("Matched job-description terms:", "Matched job-description terms:") + "** " + ", ".join(report["matched_terms"][:30]))
            if report["missing_terms"]:
                st.markdown("**" + tx("Terms to review (add only if truthful):", "Review karne wale terms (sahi hon tabhi add karo):") + "** " + ", ".join(report["missing_terms"][:30]))
            st.markdown("### " + tx("Specific improvement suggestions", "Specific improvement suggestions"))
            translated_suggestions = {
                "Add a clear contact details section if relevant.": tx("Add clear contact information if relevant.", "Zaroori ho to clear contact information add karo."),
                "Add a clear summary / objective section if relevant.": tx("Add a clear summary or objective if relevant.", "Clear summary ya objective add karo."),
                "Add a clear education section if relevant.": tx("Add your education and dates.", "Apni education aur dates add karo."),
                "Add a clear experience / internship section if relevant.": tx("Add relevant experience or internships.", "Relevant experience ya internships add karo."),
                "Add a clear skills section if relevant.": tx("Add a clear skills section.", "Clear skills section add karo."),
                "Add a clear projects section if relevant.": tx("Add relevant projects with your contribution.", "Apne contribution ke saath relevant projects add karo."),
                "Add a clear certifications section if relevant.": tx("Add relevant certifications if you have them.", "Relevant certifications hon to add karo."),
                "Review missing job-description terms and add only those that truthfully match your experience.": tx("Review missing job-description terms; add only those that truthfully match your experience.", "Missing job-description terms review karo; sirf wahi add karo jo tumhare experience se sach mein match karte hain."),
                "Add relevant projects, responsibilities or outcomes; the extracted text is very short.": tx("Add relevant projects, responsibilities or outcomes; the extracted text is very short.", "Relevant projects, responsibilities ya outcomes add karo; extracted text bahut chhota hai."),
                "Consider shortening the resume and prioritising the most relevant evidence.": tx("Consider shortening the resume and prioritising the most relevant evidence.", "Resume ko chhota karke sabse relevant proof ko priority do."),
                "Tailor project and experience bullets to the target role and use measurable outcomes.": tx("Tailor project and experience bullets to the target role and use measurable outcomes.", "Project aur experience bullets ko target role ke hisaab se tailor karo aur measurable outcomes likho."),
            }
            for suggestion in report["suggestions"]:
                st.markdown("- " + translated_suggestions.get(suggestion, suggestion))
            st.info(
                tx(
                    "This score is a simple SLDG advisory checklist based on extracted text, section labels and optional keyword overlap. It is not an employer ATS score, a formatting guarantee or a hiring outcome.",
                    "Yeh score extracted text, section labels aur optional keyword overlap par based SLDG advisory checklist hai. Yeh employer ATS score, formatting guarantee ya hiring result nahi hai.",
                )
            )


elif page == "placement":
    hero(
        tx("PLACEMENT READINESS", "PLACEMENT READINESS"),
        tx("Turn preparation into visible progress.", "Preparation ko visible progress mein badlo."),
        tx(
            "Build evidence, prepare applications, practise interviews and keep a clear record of opportunities. No checklist can guarantee employment.",
            "Evidence banao, applications taiyar karo, interviews practise karo aur opportunities ka record rakho. Koi checklist employment guarantee nahi karti.",
        ),
    )
    placement_done = 0
    placement_total = sum(len(tasks) for _en, _hi, tasks in PLACEMENT_STAGES)
    for english_heading, hinglish_heading, tasks in PLACEMENT_STAGES:
        st.markdown("### " + tx(english_heading, hinglish_heading))
        for english_task, hinglish_task in tasks:
            done_box("placement:" + english_task, tx(english_task, hinglish_task))
            placement_done += int(pstate.get("placement:" + english_task, False))
    st.markdown("### " + tx("Readiness checklist progress", "Readiness checklist progress"))
    st.progress(placement_done / max(placement_total, 1))
    st.caption(tx(f"{placement_done} of {placement_total} preparation steps completed.", f"{placement_total} mein se {placement_done} preparation steps complete."))

    st.markdown("### " + tx("Interview practice", "Interview practice"))
    interview_question = st.selectbox(
        tx("Choose a practice question", "Practice question chuno"),
        INTERVIEW_QUESTIONS,
        format_func=localize,
    )
    interview_answer = st.text_area(
        tx("Draft your answer", "Apna answer draft karo"),
        height=160,
        placeholder=tx("Use a real example. For a story, describe the situation, your action and the result.", "Real example do. Story mein situation, apna action aur result batao."),
        key=f"interview_answer_{u['email']}",
    )
    if st.button(tx("Review my practice answer", "Mera practice answer review karo"), key="review_interview"):
        if not interview_answer.strip():
            st.warning(tx("Write a few lines before reviewing.", "Review se pehle kuch lines likho."))
        else:
            conn.execute(
                "INSERT INTO mock_practice(email,question,answer,created) VALUES(?,?,?,?)",
                (
                    u["email"], interview_question[0], interview_answer.strip(),
                    datetime.now().isoformat(),
                ),
            )
            conn.commit()
            word_count = len(interview_answer.split())
            st.success(tx("Practice saved privately in your local SLDG database.", "Practice tumhare local SLDG database mein private save hui."))
            checks = [
                (tx("Use a specific example.", "Specific example do."), word_count >= 25),
                (tx("Explain what you personally did.", "Tumne khud kya kiya, samjhao."), word_count >= 40),
                (tx("Close with a result or lesson.", "Result ya learning ke saath end karo."), word_count >= 55),
            ]
            for prompt, looks_ready in checks:
                st.write(("✅ " if looks_ready else "○ ") + prompt)
            st.caption(tx("These are writing prompts, not an interview score.", "Yeh writing prompts hain, interview score nahi."))
    last_practice = conn.execute(
        "SELECT question,answer,created FROM mock_practice WHERE email=? ORDER BY id DESC LIMIT 1",
        (u["email"],),
    ).fetchone()
    if last_practice:
        st.caption(tx(f"Last saved practice: {last_practice['question']} · {last_practice['created'][:10]}", f"Last saved practice: {last_practice['question']} · {last_practice['created'][:10]}"))
        with st.expander(tx("View your last saved answer", "Last saved answer dekho")):
            st.write(last_practice["answer"])

    st.markdown("### " + tx("LinkedIn profile guidance", "LinkedIn profile guidance"))
    with st.expander(tx("A simple profile checklist", "Simple profile checklist")):
        for instruction in [
            tx("Use a clear headline that names your study area or target role.", "Clear headline mein apna study area ya target role likho."),
            tx("Write a short About section with your interests and evidence from projects.", "Short About section mein interests aur projects ka proof do."),
            tx("Add accurate education, skills and project links; never claim experience you do not have.", "Sahi education, skills aur project links add karo; bina experience ke claim mat karo."),
            tx("Review contact and privacy settings before sharing your profile publicly.", "Profile public share karne se pehle contact aur privacy settings check karo."),
        ]:
            st.markdown("- " + instruction)
        st.markdown(
            f'<a href="https://www.linkedin.com/" target="_blank" rel="noopener noreferrer">{escaped(tx("Open LinkedIn", "LinkedIn kholo"))} ↗</a>',
            unsafe_allow_html=True,
        )
    st.markdown("### " + tx("Aptitude practice", "Aptitude practice"))
    st.markdown(
        f'<div class="panel"><p>{escaped(tx("Practise basic numeracy, reasoning and reading comprehension in short, regular sessions. Use practice sets that match your actual exam or role.", "Basic numeracy, reasoning aur reading comprehension ko chhote, regular sessions mein practise karo. Apne actual exam ya role se match karte practice sets chuno."))}</p>'
        f'<a href="https://www.youtube.com/results?search_query=aptitude+reasoning+practice+Hindi+beginner" target="_blank" rel="noopener noreferrer">{escaped(tx("Open aptitude practice search", "Aptitude practice search kholo"))} ↗</a></div>',
        unsafe_allow_html=True,
    )

    st.markdown("### " + tx("Job and internship application tracker", "Job aur internship application tracker"))
    with st.form("application_form"):
        application_columns = st.columns(2)
        with application_columns[0]:
            company = st.text_input(tx("Organisation / company", "Organisation / company"))
            role = st.text_input(tx("Role / internship", "Role / internship"))
            status_label = st.selectbox(
                tx("Status", "Status"),
                APPLICATION_STATUSES,
                format_func=localize,
            )
        with application_columns[1]:
            applied_on = st.date_input(tx("Date applied (or planned)", "Apply kiya (ya plan kiya) uski date"), value=date.today())
            application_link = st.text_input(tx("Official job link (optional)", "Official job link (optional)"))
            notes = st.text_area(tx("Notes / next follow-up", "Notes / agla follow-up"), height=95)
        add_application = st.form_submit_button(tx("Add to tracker", "Tracker mein add karo"))
    if add_application:
        if not company.strip() or not role.strip():
            st.error(tx("Enter both an organisation and a role.", "Organisation aur role dono bharo."))
        else:
            conn.execute(
                """INSERT INTO applications(email,company,role,status,applied_on,link,notes)
                VALUES(?,?,?,?,?,?,?)""",
                (
                    u["email"], company.strip(), role.strip(), status_label[0],
                    applied_on.isoformat(), application_link.strip(), notes.strip(),
                ),
            )
            conn.commit()
            st.rerun()
    applications = conn.execute(
        "SELECT * FROM applications WHERE email=? ORDER BY applied_on DESC,id DESC",
        (u["email"],),
    ).fetchall()
    if applications:
        for application in applications:
            with st.container():
                columns = st.columns([3, 2, 1])
                with columns[0]:
                    st.markdown(
                        f'<div class="panel"><span class="tag">{escaped(localize(next(status for status in APPLICATION_STATUSES if status[0] == application["status"])))}</span>'
                        f'<h3>{escaped(application["role"])} · {escaped(application["company"])}</h3>'
                        f'<p class="soft-note">{escaped(application["applied_on"] or "")} · {escaped(application["notes"] or "")}</p>'
                        + (
                            f'<a href="{escaped(application["link"])}" target="_blank" rel="noopener noreferrer">{escaped(tx("Open application link", "Application link kholo"))} ↗</a>'
                            if application["link"].startswith(("https://", "http://"))
                            else ""
                        )
                        + "</div>",
                        unsafe_allow_html=True,
                    )
                with columns[1]:
                    status_options = [status[0] for status in APPLICATION_STATUSES]
                    new_status = st.selectbox(
                        tx("Update status", "Status update karo"),
                        status_options,
                        index=status_options.index(application["status"])
                        if application["status"] in status_options
                        else 0,
                        format_func=lambda value: localize(next(status for status in APPLICATION_STATUSES if status[0] == value)),
                        key=f"application_status_{application['id']}",
                    )
                    if st.button(tx("Save status", "Status save karo"), key=f"save_app_{application['id']}"):
                        conn.execute(
                            "UPDATE applications SET status=? WHERE id=? AND email=?",
                            (new_status, application["id"], u["email"]),
                        )
                        conn.commit()
                        st.rerun()
                with columns[2]:
                    if st.button(tx("Remove", "Hatao"), key=f"delete_app_{application['id']}"):
                        conn.execute(
                            "DELETE FROM applications WHERE id=? AND email=?",
                            (application["id"], u["email"]),
                        )
                        conn.commit()
                        st.rerun()
    else:
        st.caption(tx("Your tracker is empty. Add an application or internship above.", "Tracker khaali hai. Upar application ya internship add karo."))
    st.markdown("### " + tx("Project and internship next steps", "Project aur internship ke next steps"))
    selected_career = CAREER_BY_ID[profile_field(u)]
    st.markdown(
        f'<div class="panel"><b>{escaped(localize(selected_career["name"]))}:</b> '
        f'{escaped(localize(selected_career["project"]))}<p class="soft-note">'
        f'{escaped(tx("Look for supervised projects, campus opportunities and verified internships. Check the employer and never pay for a job offer.", "Supervised projects, campus opportunities aur verified internships dekho. Employer verify karo aur job offer ke liye paise kabhi mat do."))}</p></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<a href="https://www.ncs.gov.in/" target="_blank" rel="noopener noreferrer">{escaped(tx("National Career Service official portal", "National Career Service official portal"))} ↗</a>',
        unsafe_allow_html=True,
    )


elif page == "profile":
    hero(
        tx("STUDENT PROFILE", "STUDENT PROFILE"),
        tx("Keep your goals and study context up to date.", "Apne goals aur study context update rakho."),
        tx(
            "Your profile, language choice, career assessment and progress are stored in the local SLDG database and remain available after you sign out on this device.",
            "Tumhari profile, language choice, career assessment aur progress local SLDG database mein save hote hain aur is device par logout ke baad bhi available rehte hain.",
        ),
    )
    with st.form("profile_update"):
        name = st.text_input(tx("Full name", "Poora naam"), value=u["name"] or "")
        email = st.text_input(tx("Email", "Email"), value=u["email"], disabled=True)
        city = st.text_input(tx("City / State", "City / State"), value=u["city"] or "")
        current_stage_index = next(
            (index for index, stage in enumerate(EDUCATION_STAGES) if stage[0] == u["stage"]),
            0,
        )
        stage_display = st.selectbox(
            tx("Education level", "Education level"),
            [localize(stage) for stage in EDUCATION_STAGES],
            index=current_stage_index,
        )
        budget = st.number_input(
            tx("Annual study budget (INR)", "Har saal ka study budget (INR)"),
            min_value=0,
            max_value=10000000,
            value=int(u["budget"] or 0),
            step=5000,
        )
        existing_interests = {
            part.strip() for part in (u["interests"] or "").split(",") if part.strip()
        }
        interest_options = [localize(career["name"]) for career in CAREERS]
        selected_interests = st.multiselect(
            tx("Career interests", "Career interests"),
            interest_options,
            default=[
                localize(career["name"])
                for career in CAREERS
                if career["name"][0] in existing_interests
            ],
        )
        goal = st.text_input(
            tx("Career or learning goal", "Career ya learning goal"),
            value=u["goal"] or "",
        )
        save_profile = st.form_submit_button(
            tx("Save profile", "Profile save karo"),
            use_container_width=True,
        )
    if save_profile:
        stage = next(
            stage[0] for stage in EDUCATION_STAGES
            if localize(stage) == stage_display
        )
        if not name.strip() or not city.strip():
            st.error(tx("Name and location cannot be empty.", "Naam aur location khaali nahi ho sakte."))
        else:
            interests = ", ".join(
                career["name"][0]
                for career in CAREERS
                if localize(career["name"]) in selected_interests
            )
            conn.execute(
                """UPDATE users SET name=?,stage=?,city=?,budget=?,interests=?,goal=?
                WHERE email=?""",
                (
                    name.strip(), stage, city.strip(), budget, interests,
                    goal.strip(), u["email"],
                ),
            )
            conn.commit()
            st.success(tx("Profile saved.", "Profile save ho gayi."))
            st.rerun()
    st.markdown("### " + tx("Your saved progress", "Tumhari saved progress"))
    saved_lesson_count = sum(
        pstate.get("lesson:" + resource["name"][0], False)
        for resource in LEARNING_RESOURCES
    )
    saved_placement_count = sum(
        pstate.get("placement:" + task[0], False)
        for _english, _hinglish, tasks in PLACEMENT_STAGES
        for task in tasks
    )
    progress_columns = st.columns(3)
    with progress_columns[0]:
        metric(tx("Lessons completed", "Complete lessons"), f"{saved_lesson_count}/{len(LEARNING_RESOURCES)}")
    with progress_columns[1]:
        metric(tx("Placement steps", "Placement steps"), f"{saved_placement_count}/{sum(len(tasks) for _, _, tasks in PLACEMENT_STAGES)}")
    with progress_columns[2]:
        metric(tx("Assessment", "Assessment"), tx("Completed", "Complete") if saved_assessment else tx("Not taken yet", "Abhi nahi diya"))
    if saved_assessment:
        st.caption(tx(f"Last assessment saved: {saved_assessment['created'][:10]}", f"Last assessment save hui: {saved_assessment['created'][:10]}"))
    st.caption(
        tx(
            "Local-only account note: this starter app has no email verification, password reset, cloud sync or production account controls. Use a unique password and back up the database securely.",
            "Local account note: is starter app mein email verification, password reset, cloud sync ya production account controls nahi hain. Unique password use karo aur database ka secure backup rakho.",
        )
    )

render_copilot_dock()

