import streamlit as st
import pandas as pd
import oracledb
from PIL import Image
import sys
import time
import gc
from datetime import datetime, timedelta
import altair as alt
import numpy as np
import streamlit.components.v1 as components
import extra_streamlit_components as stx  # 쿠키 매니저
from urllib.parse import quote  # URL parameter encoding

# [모듈 임포트]
import sql_quries as sqls
import db_config
import chart as charts

# ==========================================
# 1. 페이지 설정
# ==========================================
st.set_page_config(layout="wide", page_title="KJB DB Insight", page_icon="📊")

st.markdown("""
<style>
    /* ==========================================
       공통 레이아웃 / 배경 (광주은행 메인 톤 참고)
       ========================================== */
    .stApp {
        /* App 전체 배경 */
        background: #F5F7FC;
        font-family: "Malgun Gothic", -apple-system, BlinkMacSystemFont, system-ui, sans-serif;
        color: #3B4354;
    }

    .block-container {
        padding-top: 2.5rem !important; 
        padding-bottom: 2.5rem !important;
        max-width: 1400px;
    }

    /* 상단 헤더 바 */
    header[data-testid="stHeader"] {
        background: linear-gradient(90deg, #1F5FBF 0%, #4BA3FF 60%, #7BC3FF 100%);
        padding: 0.4rem 1.5rem;
        box-shadow: 0 2px 6px rgba(0,0,0,0.15);
    }
    header[data-testid="stHeader"] h1, 
    header[data-testid="stHeader"] h2, 
    header[data-testid="stHeader"] h3 {
        color: #ffffff !important;
    }

    /* 버튼 / 다운로드 버튼 - 추천 팔레트 Primary/Secondary */
    .stButton>button, .stDownloadButton>button {
        border-radius: 999px; 
        font-weight: 600; 
        border: 1px solid #1F5FBF; 
        background: linear-gradient(135deg,#4BA3FF,#1F5FBF);
        color: #ffffff;
        width: 100%;
        box-shadow: 0 4px 10px rgba(0,0,0,0.08);
        transition: all 0.15s ease-out;
        transform: translateY(0);
    }
    .stButton>button:hover, .stDownloadButton>button:hover {
        border-color: #174C99; 
        background: linear-gradient(135deg,#2F8CE6,#174C99);
        color: #ffffff;
    }
    .stButton>button:active, .stDownloadButton>button:active {
        transform: translateY(1px);
        box-shadow: 0 2px 6px rgba(0,0,0,0.05);
    }

    /* 컬럼 간격 */
    div[data-testid="column"] {
        padding-left: 4px !important;
        padding-right: 4px !important;
    }
    
    div[data-testid="stSelectbox"] label p, 
    div[data-testid="stDateInput"] label p {
        font-size: 1.05rem !important;
        font-weight: 700 !important;
        color: #0B2340 !important;
    }

    /* ==========================================
       사이드바 & 메뉴 (광주은행 좌측 내비 느낌)
       ========================================== */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg,#336FCC 0%,#2D66B8 50%,#224F96 100%);
        border-right: none;  /* 경계선 이질감 제거 */
        color: #ffffff;
    }

    section[data-testid="stSidebar"] > div {
        padding-top: 1.2rem;
        padding-bottom: 1.5rem;
    }

    .sidebar-home button {
        border-radius: 18px !important;
        font-weight: 700;
        box-shadow: 0 4px 14px rgba(0,0,0,.2);
        background: #ffffff;
        color: #004c99;
        border: none;
    }
    .sidebar-home button:hover {
        background-color: #e2ecff;
        color: #002b52;
    }

    .user-card {
        display: flex;
        align-items: center;
        gap: 14px;
        padding: 14px 16px;
        border-radius: 16px;
        border: 1px solid rgba(255,255,255,0.25);
        background: rgba(255,255,255,0.12);
        margin-bottom: 10px;
        box-shadow: 0 4px 10px rgba(0,0,0,0.22);
        color: #ffffff;
    }

    .user-avatar {
        width: 44px;
        height: 44px;
        border-radius: 50%;
        background: #111111;
        color: #ffffff;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 800;
        font-size: 18px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.35);
    }

    .user-logout {
        font-size: 12px;
        color: #e0edff;
        font-weight: 600;
    }

    /* 라디오 버튼 선택 색상 */
    div[role="radiogroup"] label[data-checked="true"] div[data-baseweb="radio"] > div:first-child {
        background-color: #ffffff !important; 
        border-color: #ffffff !important;
    }
    div[role="radiogroup"] label[data-checked="true"] div[data-baseweb="radio"] > div:first-child > div {
        background-color: #004c99 !important;
    }

    /* 메인 메뉴 라디오 – 글씨 가독성/크기 강화 */
    section[data-testid="stSidebar"] div[role="radiogroup"]:has(label:nth-of-type(3)) > label {
        display: flex;
        align-items: center;
        width: 100% !important;
        box-sizing: border-box;
        border-radius: 8px;
        padding: 10px 10px !important;
        font-weight: 600;
        margin-bottom: 4px !important;
        transition: all 0.2s ease;
        border: none !important; 
        background-color: transparent !important;
        color: #ffffff !important;
        font-size: 0.98rem;
        text-shadow: 0 1px 2px rgba(0,0,0,0.35);
    }
    section[data-testid="stSidebar"] div[role="radiogroup"]:has(label:nth-of-type(3)) > label * {
        color: #ffffff !important;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"]:has(label:nth-of-type(3)) > label:hover {
        background-color: rgba(0,0,0,0.18) !important; 
        transform: translateX(2px);
    }
    section[data-testid="stSidebar"] div[role="radiogroup"]:has(label:nth-of-type(3)) > label[data-checked="true"] {
        background-color: rgba(0,0,0,0.32) !important;
    }

    /* DB 선택 라디오 (가로 배치) – 글씨 흰색 + 굵게 */
    section[data-testid="stSidebar"] div[role="radiogroup"]:not(:has(label:nth-of-type(3))) {
        display: flex;
        flex-direction: row;
        gap: 15px;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"]:not(:has(label:nth-of-type(3))) > label {
        padding-right: 15px !important;
        border: none !important;
        background: transparent !important;
        color: #ffffff !important;
        font-weight: 600;
        text-shadow: 0 1px 2px rgba(0,0,0,0.35);
    }
    section[data-testid="stSidebar"] div[role="radiogroup"]:not(:has(label:nth-of-type(3))) > label * {
        color: #ffffff !important;
    }
    div[role="radiogroup"] label div[data-testid="stMarkdownContainer"] {
        width: 100%;
        line-height: 1.2;
    }

    /* 입력 박스(Selectbox & TextInput) */
    div[data-testid="stSelectbox"] > div[data-baseweb="select"] > div,
    div[data-testid="stTextInput"] > div[data-baseweb="input"] > div {
        border: 1px solid #b0b0b0 !important; 
        border-radius: 8px !important;
        background-color: #ffffff !important;
        color: #333 !important;
    }
    div[data-testid="stSelectbox"] > div[data-baseweb="select"] > div:hover,
    div[data-testid="stTextInput"] > div[data-baseweb="input"] > div:hover {
        border-color: #004c99 !important;
    }

    hr {
        margin: 1.5em 0;
        border-color: #e0e5ee;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# [설정] 쿠키 매니저 초기화
# ==========================================
def get_manager():
    return stx.CookieManager()

cookie_manager = get_manager()

# ==========================================
# 2. 성능 최적화용 캐싱 함수
# ==========================================

@st.cache_data(max_entries=1)
def get_cached_logo():
    """
    로고 우선순위
    1) 앱 루트의 logo.png
    2) Cursor assets 경로에 저장된 KJB CI 이미지
    """
    # 1. 현재 작업 폴더의 logo.png 우선
    try:
        return Image.open("logo.png")
    except Exception:
        pass

    # 2. Cursor assets 쪽에 저장된 CI 이미지 fallback
    try:
        return Image.open(
            r"C:\Users\rchwi\.cursor\projects\d-999-DEV-CURSOR\assets\c__Users_rchwi_AppData_Roaming_Cursor_User_workspaceStorage_836a9d99313f832fb9c0210310b06cb9_images_logo-bc1b6f61-95bd-4f47-9d56-7b3728f3b247.png"
        )
    except Exception:
        return None

@st.cache_data(ttl=3600, max_entries=50, show_spinner=False)
def get_cached_sid_list():
    conn = db_config.get_connection()
    if not conn: return []
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute(sqls.GET_SID_LIST)
        return [row[0] for row in cursor.fetchall()]
    except Exception as e:
        st.error(f"SID 목록 조회 실패: {e}")
        return []
    finally:
        if cursor:
            try: cursor.close()
            except: pass
        if conn:
            conn.close()

@st.cache_data(ttl=600, max_entries=200, show_spinner=False)
def get_cached_list_data(query, sid):
    conn = db_config.get_connection()
    if not conn: return []
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute(query, sid=sid)
        return [row[0] for row in cursor.fetchall()]
    except Exception as e: return []
    finally:
        if cursor:
            try: cursor.close()
            except: pass
        if conn:
            conn.close()

@st.cache_data(ttl=300, max_entries=20, show_spinner=False)
def get_cached_dataframe(query, params):
    conn = db_config.get_connection()
    if not conn: return pd.DataFrame()
    try:
        with st.spinner("데이터 조회 중..."):
            return pd.read_sql(query, conn, params=params)
    except Exception as e:
        st.error(f"데이터 조회 실패: {e}")
        return pd.DataFrame()
    finally:
        if conn: conn.close()
        gc.collect()

# ==========================================
# 3. 세션 상태 초기화
# ==========================================
if 'logged_in' not in st.session_state: st.session_state.logged_in = False
if 'user_id' not in st.session_state: st.session_state.user_id = None
if 'ts_limit' not in st.session_state: st.session_state.ts_limit = 100
if 'tbl_limit' not in st.session_state: st.session_state.tbl_limit = 100
if 'last_sid' not in st.session_state: st.session_state.last_sid = None
if 'view_mode' not in st.session_state: st.session_state.view_mode = 'list'
if 'menu_selection' not in st.session_state: st.session_state.menu_selection = "🚀 Top Growth Tables"
if 'popup_view_limit' not in st.session_state: st.session_state.popup_view_limit = 100
if 'trend_view_limit' not in st.session_state: st.session_state.trend_view_limit = 100
if 'pop_search_run' not in st.session_state: st.session_state.pop_search_run = False
if 'manual_search_run' not in st.session_state: st.session_state.manual_search_run = False
if 'growth_view_limit' not in st.session_state: st.session_state.growth_view_limit = 100
if 'top_search_run' not in st.session_state: st.session_state.top_search_run = False
if 'logout_requested' not in st.session_state: st.session_state.logout_requested = False
if 'fav_sid' not in st.session_state: st.session_state.fav_sid = None
if 'fav_menu' not in st.session_state: st.session_state.fav_menu = None
if 'dark_mode' not in st.session_state: st.session_state.dark_mode = False

def reset_pop_state(): st.session_state.pop_search_run = False
def reset_manual_state(): st.session_state.manual_search_run = False
def reset_top_state(): st.session_state.top_search_run = False

def convert_df(df):
    return df.to_csv(index=False).encode('utf-8-sig')

FORECAST_OPTIONS = {"3개월": 90, "6개월": 180, "1년": 365, "2년": 730, "3년": 1095, "4년": 1460, "5년": 1825}

# ==========================================
# 날짜 버튼 처리 함수
# ==========================================
def set_date_range_callback(days, start_key, end_key, run_state_key=None):
    end_d = datetime.now().date()
    start_d = end_d - timedelta(days=days)
    st.session_state[start_key] = start_d
    st.session_state[end_key] = end_d
    if run_state_key: st.session_state[run_state_key] = False

def render_date_range_buttons(start_key, end_key, run_state_key=None):
    st.markdown("""<style>.date-header { font-weight: bold; color: #333; margin-bottom: 5px; font-size: 1rem; } div[data-testid="column"] { padding: 0 2px !important; } div[data-testid="column"] > div > div > div > div > button { background-color: #ffffff; border: 1px solid #ddd; color: #333; font-size: 0.8rem; padding: 0.25rem 0.5rem; } div[data-testid="column"] > div > div > div > div > button:hover { border-color: #4CAF50; color: #4CAF50; background-color: #f1f8e9; }</style>""", unsafe_allow_html=True)
    with st.container():
        st.markdown('<div class="date-header">📅 기간선택(Period)</div>', unsafe_allow_html=True)
        presets = [("1일", 1), ("7일", 7), ("30일", 30), ("90일", 90), ("180일", 180), ("1년", 365), ("2년", 730), ("3년", 1095), ("4년", 1460), ("5년", 1825)]
        cols = st.columns(10, gap="small")
        for i, (label, days) in enumerate(presets):
            with cols[i]:
                st.button(label, key=f"btn_{start_key}_{days}", use_container_width=True, on_click=set_date_range_callback, args=(days, start_key, end_key, run_state_key))
    st.markdown('<div style="margin-bottom: -15px;"></div>', unsafe_allow_html=True)

# ==========================================
# 4. 공통 뷰 및 상세 기능 함수
# ==========================================
def render_common_view(sid, menu_type):
    if menu_type == "Tablespace":
        sql_dates = sqls.GET_TBS_DATES; sql_all = sqls.GET_TBS_ALL_BY_DATE; limit_key = 'ts_limit'; target_col = 'TABLESPACE_NAME'; csv_prefix = 'Tablespace_List'
    else: 
        sql_dates = sqls.GET_TBL_DATES; sql_all = sqls.GET_TBL_ALL_BY_DATE; limit_key = 'tbl_limit'; target_col = 'TABLE_NAME'; csv_prefix = 'Table_List'

    st.markdown(
        f"""
        <div class="section-title-row">
            <h1 style="font-weight: 700; color: #0B2340; margin-bottom: 4px;">{menu_type} Management</h1>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if not sid or sid == "N/A": st.warning("데이터베이스(SID)를 선택해주세요."); return

    if st.session_state.view_mode == 'list':
        col_head, col_btn = st.columns([4, 1])
        with col_head: st.markdown("### 📋 전체 현황 목록")
        with col_btn:
            if st.button("🔍 상세 추이 및 예측", use_container_width=True, key=f"go_trend_{menu_type}"):
                st.session_state.view_mode = 'trend'; st.session_state.manual_search_run = False; st.rerun()

        date_list = get_cached_list_data(sql_dates, sid)
        if date_list:
            d_col_db, d_col_label, d_col_sel, d_col_space = st.columns([1.6, 0.6, 2.5, 1.3])
            with d_col_db: st.markdown(f"""<div style="display: flex; align-items: center; height: 45px;"><span style="font-size: 1.05rem; font-weight: bold; color: #004c99; background-color: #f0f7ff; padding: 6px 12px; border-radius: 5px; border: 1px solid #e0e0e0; white-space: nowrap; min-width: 220px; text-align: center;">Current Database : {sid}</span></div>""", unsafe_allow_html=True)
            with d_col_label: st.markdown('<div style="display: flex; align-items: center; justify-content: flex-end; height: 45px; font-weight: bold;">📅 조회일자</div>', unsafe_allow_html=True)
            with d_col_sel: selected_date = st.selectbox("조회 일자:", date_list, index=0, label_visibility="collapsed", key=f"date_sel_{menu_type}")
            
            df_all = get_cached_dataframe(sql_all, params={"sid": sid, "sel_date": selected_date})
            if not df_all.empty:
                df_all = df_all.rename(columns=lambda x: x.replace('MB', 'GB').replace('mb', 'gb'))
            
            current_limit = st.session_state[limit_key]
            df_display = df_all.head(current_limit)

            # 상단 요약 바
            st.markdown(
                f"""
                <div class="table-summary-bar">
                    <div>총 <strong>{len(df_all):,}</strong>건 중 상위 <strong>{len(df_display):,}</strong>건 표시 · 선택 SID: <strong>{sid}</strong> · 기준일자: <strong>{selected_date}</strong></div>
                    <div>💡 행을 클릭하면 상세 추이 팝업이 새 창으로 열립니다.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            event = st.dataframe(df_display, use_container_width=True, hide_index=True, on_select="rerun", selection_mode="single-row", key=f"list_table_{menu_type}")
            
            if len(event.selection.rows) > 0:
                row_idx = event.selection.rows[0]
                if target_col in df_display.columns:
                    target_val = df_display.iloc[row_idx][target_col]
                    js_code = f"""<script>window.open("?page=popup&sid={quote(str(sid), safe='')}&target={quote(str(target_val), safe='')}&type={quote(str(menu_type), safe='')}", "db_monitor_popup", "width=1400,height=1200");</script>"""
                    components.html(js_code, height=0)
                else: st.error(f"Error: '{target_col}' column not found in data.")

            btn_c1, btn_c2, btn_c3, btn_space = st.columns([1.2, 1.2, 2.0, 5.6])
            with btn_c1: 
                if st.button("View More", key=f"more_{menu_type}"): st.session_state[limit_key] = min(st.session_state[limit_key] + 100, 5000); st.rerun()
            with btn_c2: 
                if st.button("View All", key=f"all_{menu_type}"): st.session_state[limit_key] = len(df_all); st.rerun()
            with btn_c3: st.download_button(label="📥 Export to Excel", data=convert_df(df_all), file_name=f'{csv_prefix}_{selected_date}.csv', mime='text/csv')
        else: st.warning("데이터가 없거나 DB 연결에 실패했습니다.")
    else: render_manual_search(sid, menu_type)

def render_manual_search(selected_sid, type_label):
    col_main, col_btn = st.columns([4, 1])
    with col_main: st.markdown(f"""<div style='display: flex; align-items: center; gap: 15px;'><h3 style='margin: 0; padding: 0; white-space: nowrap;'>📈 상세 추이 및 예측</h3><span style='font-size: 1.0rem; font-weight: bold; color: #004c99; background-color: #f0f7ff; padding: 6px 12px; border-radius: 5px; border: 1px solid #e0e0e0; white-space: nowrap;'>Current Database : {selected_sid}</span></div>""", unsafe_allow_html=True)
    with col_btn:
        if st.button("⬅ 목록으로 돌아가기", use_container_width=True): st.session_state.view_mode = 'list'; st.session_state.manual_search_run = False; st.rerun()
    st.divider()

    f_col1, f_col2, f_col3, f_col4 = st.columns([1.6, 1.2, 1.2, 0.8])
    remaining_gb = 0 
    with f_col1: 
        st.markdown("<div style='height: 4px;'></div>", unsafe_allow_html=True)
        show_forecast = st.checkbox("Enable Predictive Analytics", value=False)
    if show_forecast:
        with f_col2: forecast_period = st.selectbox("예측 기간", list(FORECAST_OPTIONS.keys())); forecast_days_val = FORECAST_OPTIONS[forecast_period]
        with f_col3: remaining_gb = st.number_input("잔여용량(GB)", min_value=0.0, value=0.0, step=10.0)
        with f_col4:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            if st.button("조회", key="forecast_run_btn", use_container_width=True): st.session_state.manual_search_run = True
    else: forecast_period = "30일"; forecast_days_val = 30
    
    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    c1, c2, c3, c4, c5, c6 = st.columns([1.2, 1, 1, 0.85, 2.4, 0.6])
    
    if "man_start_date" not in st.session_state: st.session_state.man_start_date = datetime.now() - timedelta(days=365)
    if "man_end_date" not in st.session_state: st.session_state.man_end_date = datetime.now()
    
    with c1: chart_type = st.selectbox("**📊 차트 유형**", ("Line (선)", "Bar (막대)", "Area (영역)", "Scatter (점)"), index=0, on_change=reset_manual_state)
    with c2: start_date = st.date_input("**📅 시작일**", key="man_start_date", on_change=reset_manual_state)
    with c3: end_date = st.date_input("**📅 종료일**", key="man_end_date", on_change=reset_manual_state)
    
    with c4:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        input_method = st.radio("검색 방식:", ("목록 선택", "직접 입력"), key="manual_search_method", label_visibility="collapsed", on_change=reset_manual_state)
    with c5:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        target_name = ""
        if input_method == "목록 선택":
            if type_label == "Tablespace": list_sql = sqls.GET_TBS_NAMES
            else: list_sql = sqls.GET_TBL_NAMES
            options = get_cached_list_data(list_sql, selected_sid)
            target_name = st.selectbox(f"{type_label} 선택:", options, label_visibility="collapsed", on_change=reset_manual_state)
        else: target_name = st.text_input(f"{type_label}명 입력", label_visibility="collapsed", on_change=reset_manual_state)
    with c6:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("조회", key="manual_exec_btn", use_container_width=True): st.session_state.manual_search_run = True

    render_date_range_buttons("man_start_date", "man_end_date", "manual_search_run")

    if st.session_state.manual_search_run and target_name:
        target_name = target_name.upper()
        s_str = start_date.strftime("%Y%m%d") + "0000"; e_str = end_date.strftime("%Y%m%d") + "2359"
        search_params = {"target": target_name, "sid": selected_sid, "s_str": s_str, "e_str": e_str}
        if type_label == "Tablespace": df_trend = get_cached_dataframe(sqls.GET_TBS_TREND, search_params)
        else: df_trend = get_cached_dataframe(sqls.GET_TBL_TREND, search_params)
             
        if not df_trend.empty:
            charts.draw_advanced_chart(df_trend, f"[대상 : {target_name}]", chart_type, show_forecast, forecast_days_val, forecast_period, remaining_gb, 
                                       is_popup=False, force_start_date=start_date, force_end_date=end_date)
            with st.expander("상세 데이터 확인", expanded=False):
                if 'trend_view_limit' not in st.session_state: st.session_state.trend_view_limit = 100
                df_display = df_trend.head(st.session_state.trend_view_limit)
                df_display = df_display.rename(columns=lambda x: x.replace('MB', 'GB').replace('mb', 'gb'))
                st.dataframe(df_display, use_container_width=True)
                tb1, tb2, tb3, tspace = st.columns([1.2, 1.2, 2.0, 5.6])
                with tb1:
                    if st.button("View More", key="trend_more"): st.session_state.trend_view_limit = min(st.session_state.trend_view_limit + 100, 5000); st.rerun()
                with tb2:
                    if st.button("View All", key="trend_all"): st.session_state.trend_view_limit = len(df_trend); st.rerun()
                with tb3:
                    st.download_button(label="📥 Export to Excel", data=convert_df(df_trend), file_name=f'{target_name}_Trend.csv', mime='text/csv')
        else: st.warning("데이터가 없습니다.")
    else:
        if not st.session_state.manual_search_run: st.info("조건을 선택하고 [조회] 버튼을 눌러주세요.")
    st.markdown('<div style="height: 20px;"></div>', unsafe_allow_html=True)

# ==========================================
# [수정] 급등 테이블 목록 조회 화면 (Top Growth)
# ==========================================
def render_top_growth_view(sidebar_sid):
    st.markdown(
        """
        <div class="section-title-row">
            <h1 style="font-weight: 700; color: #0B2340; margin-bottom: 4px;">Top Growth Tables</h1>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c_db, c_start, c_end, c_btn = st.columns([1.2, 1, 1, 0.5])
    
    with c_db:
        sid_list = get_cached_sid_list()
        db_options = ["전체"] + sid_list
        selected_db = st.selectbox("🗄️ Database", db_options, index=0, key="top_growth_db_selector", on_change=reset_top_state)

    if selected_db == "전체":
        current_sid_param = "" 
        display_sid = "ALL DATABASES"
    else:
        current_sid_param = selected_db
        display_sid = selected_db

    if "top_start_date" not in st.session_state:
        st.session_state.top_start_date = datetime.now() - timedelta(days=1)
    if "top_end_date" not in st.session_state:
        st.session_state.top_end_date = datetime.now()

    with c_start: 
        start_date = st.date_input("📅 Start Date (과거)", key="top_start_date", on_change=reset_top_state)
    with c_end: 
        end_date = st.date_input("📅 End Date (현재)", key="top_end_date", on_change=reset_top_state)
    with c_btn:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("조회", key="top_exec_btn", use_container_width=True):
            st.session_state.top_search_run = True

    render_date_range_buttons("top_start_date", "top_end_date", "top_search_run")
    st.divider()

    if not st.session_state.top_search_run:
        st.session_state.top_search_run = True

    if st.session_state.top_search_run:
        s_str = start_date.strftime("%Y%m%d")
        e_str = end_date.strftime("%Y%m%d")
        
        df = get_cached_dataframe(sqls.GET_TOP_GROWTH_LIST, {'sid': current_sid_param, 's_str': s_str, 'e_str': e_str})

        if not df.empty:
            df_display = df.head(st.session_state.growth_view_limit)

            # 급등 위험 경고 배지
            max_inc = None
            if "INCRE_SEGSIZE_D(MB)" in df.columns:
                try:
                    max_inc = df["INCRE_SEGSIZE_D(MB)"].max()
                except Exception:
                    max_inc = None
            if max_inc is not None and max_inc >= 5000:
                st.warning(f"⚠ 최근 기간 동안 최대 {max_inc:,.0f} MB 이상 증가한 고위험 테이블이 포함되어 있습니다.")

            st.markdown(
                f"""
                <div class="table-summary-bar">
                    <div>📊 대상 DB: <strong>{display_sid}</strong> · 기준일: <strong>{start_date.strftime('%Y-%m-%d')}</strong> vs <strong>{end_date.strftime('%Y-%m-%d')}</strong></div>
                    <div>총 <strong>{len(df):,}</strong>건 중 상위 <strong>{len(df_display):,}</strong>건 표시 · 행 클릭 시 상세 추이 팝업</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            
            event = st.dataframe(
                df_display, 
                use_container_width=True, 
                hide_index=True, 
                on_select="rerun", 
                selection_mode="single-row",
                key="top_growth_table"
            )

            c_btn1, c_btn2, c_btn3, c_empty = st.columns([1.2, 1.2, 1.5, 5])
            
            with c_btn1:
                if st.session_state.growth_view_limit < len(df):
                    if st.button("View More (+100)", key="growth_view_more"):
                        st.session_state.growth_view_limit += 100
                        st.rerun()
                else:
                    if st.button("Reset (Top 100)", key="growth_reset"):
                        st.session_state.growth_view_limit = 100
                        st.rerun()
            
            with c_btn2:
                if st.session_state.growth_view_limit < len(df):
                    if st.button("View All", key="growth_view_all"):
                        st.session_state.growth_view_limit = len(df)
                        st.rerun()
            
            with c_btn3:
                st.download_button(
                    label="📥 Export to Excel", 
                    data=convert_df(df), 
                    file_name=f'{display_sid}_Top_Growth_{start_date}_vs_{end_date}.csv', 
                    mime='text/csv'
                )

            if len(event.selection.rows) > 0:
                row_idx = event.selection.rows[0]
                target_col = 'TABLE_NAME' 
                popup_sid = df_display.iloc[row_idx]['SID'] if 'SID' in df_display.columns else (sidebar_sid if sidebar_sid else "PCBS")

                if target_col in df_display.columns:
                    target_val = df_display.iloc[row_idx][target_col]
                    js_code = f"""<script>window.open("?page=popup&sid={quote(str(popup_sid), safe='')}&target={quote(str(target_val), safe='')}&type=Table", "db_monitor_popup", "width=1200,height=900");</script>"""
                    components.html(js_code, height=0)
                else: st.error(f"데이터에 '{target_col}' 컬럼이 없습니다.")
        else:
            st.warning(f"선택한 기간({start_date} ~ {end_date})에 비교할 데이터가 부족하거나 변동 내역이 없습니다.")

# ==========================================
# Database 전체 용량 관리
# ==========================================
def render_db_management(sid):
    st.markdown(
        """
        <div class="section-title-row">
            <h1 style="font-weight: 700; color: #0B2340; margin-bottom: 4px;">Database Capacity Trend</h1>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if not sid or sid == "N/A": st.warning("데이터베이스(SID)를 선택해주세요."); return

    col_main, col_btn = st.columns([4, 1])
    with col_main:
        st.markdown(f"""<div style='display: flex; align-items: center; gap: 15px;'>
            <h3 style='margin: 0; padding: 0; white-space: nowrap;'>📈 전체 데이터베이스 용량 추이</h3>
            <span style='font-size: 1.0rem; font-weight: bold; color: #004c99; background-color: #f0f7ff; padding: 6px 12px; border-radius: 5px; border: 1px solid #e0e0e0; white-space: nowrap;'>Current Database : {sid}</span>
            </div>""", unsafe_allow_html=True)
    st.divider()

    f_col1, f_col2, f_col3, f_col4 = st.columns([1.6, 1.2, 1.2, 0.8])
    remaining_gb = 0 
    with f_col1: 
        st.markdown("<div style='height: 4px;'></div>", unsafe_allow_html=True)
        show_forecast = st.checkbox("Enable Predictive Analytics (예측 분석)", value=False, key="db_forecast_check")
    if show_forecast:
        with f_col2:
            forecast_period = st.selectbox("예측 기간", list(FORECAST_OPTIONS.keys()), key="db_forecast_period")
            forecast_days_val = FORECAST_OPTIONS[forecast_period]
        with f_col3: remaining_gb = st.number_input("전체 잔여용량(GB)", min_value=0.0, value=0.0, step=10.0, key="db_remain_gb")
        with f_col4:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            if st.button("조회", key="db_forecast_run_btn", use_container_width=True): st.session_state.manual_search_run = True
    else: forecast_period = "30일"; forecast_days_val = 30
    
    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns([1.2, 1, 1, 0.8])
    
    if "db_start_date" not in st.session_state: st.session_state.db_start_date = datetime.now() - timedelta(days=90)
    if "db_end_date" not in st.session_state: st.session_state.db_end_date = datetime.now()

    with c1: 
        chart_type = st.selectbox("**📊 차트 유형**", ("Line (선)", "Bar (막대)", "Area (영역)", "Scatter (점)"), index=2, key="db_chart_type", on_change=reset_manual_state)
    with c2: start_date = st.date_input("**📅 시작일**", key="db_start_date", on_change=reset_manual_state)
    with c3: end_date = st.date_input("**📅 종료일**", key="db_end_date", on_change=reset_manual_state)
    with c4:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("전체 용량 조회", key="db_exec_btn", use_container_width=True): st.session_state.manual_search_run = True

    render_date_range_buttons("db_start_date", "db_end_date", "manual_search_run")

    if st.session_state.manual_search_run:
        s_str = start_date.strftime("%Y%m%d") + "0000"
        e_str = end_date.strftime("%Y%m%d") + "2359"
        search_params = {"sid": sid, "s_str": s_str, "e_str": e_str}
        df_trend = get_cached_dataframe(sqls.GET_DB_TOTAL_TREND, search_params)
             
        if not df_trend.empty:
            charts.draw_advanced_chart(
                df_trend, f"[대상 : {sid} DB]", chart_type, show_forecast, forecast_days_val, forecast_period, remaining_gb, 
                is_popup=False, force_start_date=start_date, force_end_date=end_date
            )
            with st.expander("상세 데이터 확인 (일자별 전체 용량)", expanded=True):
                df_display = df_trend.copy()
                df_display['LOGTIME'] = pd.to_datetime(df_display['LOGTIME']).dt.strftime('%Y-%m-%d %H:%M')
                df_display = df_display.rename(columns={'TOTAL_GB': 'Total Capacity (GB)'})
                st.dataframe(df_display, use_container_width=True)
                st.download_button(label="📥 Export to Excel", data=convert_df(df_trend), file_name=f'{sid}_Total_Usage_Trend.csv', mime='text/csv')
        else: st.warning("해당 기간에 데이터가 없습니다.")
    else: st.info("조회 조건을 확인 후 [전체 용량 조회] 버튼을 눌러주세요.")

# ==========================================
# 팝업 페이지 (popup_page)
# ==========================================
def popup_page():
    try:
        params = st.query_params
        url_sid = params.get("sid", "")
        url_target_name = params.get("target", "")
        target_type = params.get("type", "Tablespace") 
    except: st.error("잘못된 접근입니다."); return

    st.markdown("""<style>.stApp { background-color: #ffffff; } header {visibility: hidden;} .block-container {padding-top: 1rem; padding-bottom: 1rem;} label[data-testid="stCheckbox"] p {font-size: 1.1rem !important; font-weight: bold !important;} </style>""", unsafe_allow_html=True)
    st.markdown(f"### 📊 상세 분석 팝업 <span style='font-size:1rem; color:#666'>({target_type})</span>", unsafe_allow_html=True)
    
    try:
        sid_options = get_cached_sid_list()
        sid_default_ix = sid_options.index(url_sid) if url_sid in sid_options else 0
        col_sid, col_method, col_target = st.columns([1, 0.7, 1.4])
        
        with col_sid: current_sid = st.selectbox("**🗄️ 데이터베이스(SID) 선택**", sid_options, index=sid_default_ix, on_change=reset_pop_state)
        with col_method:
            st.markdown("<div style='height: 4px;'></div>", unsafe_allow_html=True) 
            popup_input_method = st.radio("방식", ("목록 선택", "직접 입력"), horizontal=True, label_visibility="collapsed", key="popup_radio", on_change=reset_pop_state)
        current_target = url_target_name
        with col_target:
            if popup_input_method == "목록 선택":
                if target_type == "Tablespace": list_sql = sqls.GET_TBS_NAMES
                else: list_sql = sqls.GET_TBL_NAMES
                options = get_cached_list_data(list_sql, current_sid)
                default_ix = options.index(url_target_name) if url_target_name in options else 0
                current_target = st.selectbox(f"**🗄️ 분석 대상 {target_type} 선택**", options, index=default_ix, on_change=reset_pop_state)
            else: current_target = st.text_input(f"{target_type}명 입력", value=url_target_name, key="popup_text_input", on_change=reset_pop_state)

        st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns([1.2, 1, 1, 0.8])
        if "pop_start_date" not in st.session_state: st.session_state.pop_start_date = datetime.now() - timedelta(days=90)
        if "pop_end_date" not in st.session_state: st.session_state.pop_end_date = datetime.now()

        with c1: chart_type = st.selectbox("**📊 차트 유형**", ("Line (선)", "Bar (막대)", "Area (영역)", "Scatter (점)"), index=0, on_change=reset_pop_state)
        with c2: start_date = st.date_input("**📅 시작일**", key="pop_start_date", on_change=reset_pop_state)
        with c3: end_date = st.date_input("**📅 종료일**", key="pop_end_date", on_change=reset_pop_state)
        
        with c4: st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True); exec_search = st.button("조회", key="pop_exec_btn", use_container_width=True)
        
        render_date_range_buttons("pop_start_date", "pop_end_date", "pop_search_run")
        st.divider()
        f_col1, f_col2, f_col3, f_col4 = st.columns([1.6, 1.2, 1.2, 0.8])
        remaining_gb = 0
        with f_col1: 
            st.markdown("<div style='height: 4px;'></div>", unsafe_allow_html=True)
            show_forecast = st.checkbox("Enable Predictive Analytics", value=False)
        if show_forecast:
            with f_col2: forecast_period = st.selectbox("예측 기간", list(FORECAST_OPTIONS.keys())); forecast_days_val = FORECAST_OPTIONS[forecast_period]
            with f_col3: remaining_gb = st.number_input("잔여용량(GB)", min_value=0.0, value=0.0, step=10.0)
            with f_col4:
                st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                if st.button("조회", key="pop_forecast_run", use_container_width=True): st.session_state.pop_search_run = True
        else: forecast_period = "30일"; forecast_days_val = 30

        if exec_search: st.session_state.pop_search_run = True

        if st.session_state.pop_search_run and current_target and current_sid:
            current_target = current_target.upper() 
            s_str = start_date.strftime("%Y%m%d") + "0000"; e_str = end_date.strftime("%Y%m%d") + "2359"
            search_params = {"target": current_target, "sid": current_sid, "s_str": s_str, "e_str": e_str}
            if target_type == "Tablespace": df_trend = get_cached_dataframe(sqls.GET_TBS_TREND, search_params)
            else: df_trend = get_cached_dataframe(sqls.GET_TBL_TREND, search_params)
            
            if not df_trend.empty:
                st.session_state.last_sid = current_sid
                charts.draw_advanced_chart(df_trend, f"[대상 : {current_target}]", chart_type, show_forecast, forecast_days_val, forecast_period, remaining_gb, 
                                           is_popup=True, force_start_date=start_date, force_end_date=end_date)
                with st.expander("상세 데이터 보기", expanded=False):
                    if 'popup_view_limit' not in st.session_state: st.session_state.popup_view_limit = 100
                    df_display = df_trend.head(st.session_state.popup_view_limit)
                    df_display = df_display.rename(columns=lambda x: x.replace('MB', 'GB').replace('mb', 'gb'))
                    st.dataframe(df_display, use_container_width=True)
                    pb1, pb2, pb3, pspace = st.columns([1.2, 1.2, 2.0, 5.6])
                    with pb1:
                        if st.button("View More", key="pop_more"): st.session_state.popup_view_limit = min(st.session_state.popup_view_limit + 100, 5000); st.rerun()
                    with pb2:
                        if st.button("View All", key="pop_all"): st.session_state.popup_view_limit = len(df_trend); st.rerun()
                    with pb3: st.download_button(label="📥 Export to Excel", data=convert_df(df_trend), file_name=f'{current_target}_Popup.csv', mime='text/csv')
            else: st.warning(f"선택/입력한 '{current_target}'에 해당하는 데이터가 없습니다.")
        else:
            if not st.session_state.pop_search_run: st.info("조건을 선택하고 [조회] 버튼을 눌러주세요.")
            
    except Exception as e: st.error(f"데이터 조회 오류: {e}")

# ==========================================
# 5. 로그인 및 메인 대시보드 함수
# ==========================================
def login_page():
    st.markdown("""<style>
    .stApp { 
        background: radial-gradient(circle at top, #FFFFFF 0, #F5F7FC 45%, #E3E9F7 100%);
        font-family: "Malgun Gothic", -apple-system, BlinkMacSystemFont, system-ui, sans-serif; 
    } 
    .footer { 
        width: 100%; 
        font-size: 13px; 
        color: #8088a0; 
        text-align: center; 
        padding-top: 40px; 
        padding-bottom: 20px; 
        border-top: 1px solid #dde3f0; 
        margin-top: 50px; 
    } 
    </style>""", unsafe_allow_html=True)
    st.markdown("<br><br>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        logo = get_cached_logo()
        if logo: 
            st.image(logo, use_container_width=True) 
        else: 
            st.markdown("<h2 style='text-align:center; color:#004c99; margin-bottom:4px;'>KJB DB Insight</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align:center; color:#5f6b8a; margin-bottom:24px;'>광주은행 데이터베이스 용량 모니터링 · 예측 서비스</p>", unsafe_allow_html=True)
        st.markdown("### 🔒 로그인")
        with st.form("login_form"):
            username = st.text_input("아이디"); password = st.text_input("비밀번호", type="password")
            if st.form_submit_button("로그인", use_container_width=True):
                users_conf = st.secrets.get("credentials", {})
                if username in users_conf and users_conf[username] == password:
                    st.session_state.logged_in = True; st.session_state.user_id = username
                    
                    # [로그인 성공]
                    cookie_manager.set("auth_token", username, expires_at=datetime.now() + timedelta(days=7), key="set_auth_token")
                    st.success("로그인 성공! 접속 중입니다...")
                    time.sleep(1) # 쿠키 저장 대기
                    st.rerun()
                else: st.error("아이디 또는 비밀번호가 잘못되었습니다.")
    st.markdown("""<div class="footer">© KJB DB Insight · Designed & Developed by <b>chany.yoo@kjbank.com</b></div>""", unsafe_allow_html=True)

def main_dashboard():
    # 기본 메인 스타일 (광주은행 홈페이지 톤)
    st.markdown("""<style>
    .stApp { 
        background: #F5F7FC; 
        font-family: "Malgun Gothic", -apple-system, BlinkMacSystemFont, system-ui, sans-serif; 
        color: #222;
    } 
    h1, h2, h3 { 
        color: #0B2340 !important; 
        font-weight: 700 !important; 
        letter-spacing: -0.5px; 
    } 
    .mck-card { 
        background-color: #ffffff; 
        padding: 24px 26px; 
        border: 1px solid #d6dde8; 
        border-radius: 10px; 
        margin-bottom: 25px; 
        box-shadow: 0 4px 12px rgba(0,0,0,0.04);
    } 
    .stDataFrame { 
        border: none !important; 
        background-color: #ffffff;
    } 
    div[data-testid="metric-container"] { 
        background-color: #ffffff; 
        border: 1px solid #dde4f0; 
        padding: 14px 18px; 
        border-radius: 10px; 
        box-shadow: 0 3px 8px rgba(0,0,0,0.03);
        transition: box-shadow 0.15s ease-out, transform 0.15s ease-out;
    } 
    div[data-testid="metric-container"]:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 16px rgba(0,0,0,0.06);
    }
    .footer { 
        width: 100%; 
        font-size: 13px; 
        color: #8088a0; 
        text-align: center; 
        padding-top: 32px; 
        padding-bottom: 20px; 
        border-top: 1px solid #dde3f0; 
        margin-top: 40px; 
    }
    /* 상단 히어로 카드 */
    .hero-card {
        /* 상단 카드 배경을 거의 흰색으로 통일해 텍스트 대비를 높임 */
        background: #FFFFFF;
        border-radius: 10px;
        border: 1px solid #D6DDEB;
        padding: 14px 18px;
        box-shadow: 0 6px 15px rgba(15, 35, 95, 0.06);
        margin-bottom: 12px;
        width: 100%;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
        transition: box-shadow 0.2s ease-out, transform 0.2s ease-out;
    }
    .hero-title {
        font-size: 1.25rem;
        font-weight: 800;
        color: #051C2C;
        margin-bottom: 4px;
    }
    .hero-subtitle {
        font-size: 0.95rem;
        color: #111111;  /* 슬로건 설명을 진한 검정에 가깝게 */
    }
    .hero-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 10px;
        border-radius: 999px;
        background: rgba(31,95,191,0.06);
        color: #1F5FBF;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .hero-metrics {
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        justify-content: flex-end;
    }
    .hero-metric-item {
        background: #ffffff;
        border-radius: 10px;
        padding: 10px 14px;
        min-width: 150px;
        border: 1px solid #E0E6F2;
        box-shadow: 0 4px 10px rgba(0,0,0,0.02);
    }
    .hero-metric-label {
        font-size: 0.8rem;
        color: #7C869C;
        margin-bottom: 4px;
        font-weight: 600;
    }
    .hero-metric-value {
        font-size: 1.1rem;
        font-weight: 700;
        color: #0B2340;
    }
    .hero-card:hover {
        box-shadow: 0 10px 24px rgba(15, 35, 95, 0.10);
        transform: translateY(-1px);
    }
    .section-title-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 6px;
    }
    .table-summary-bar {
        background: #F5F7FC;
        border-radius: 8px;
        border: 1px solid #D6DDE8;
        padding: 8px 12px;
        font-size: 0.85rem;
        color: #5F6B8A;
        margin-bottom: 8px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .table-summary-bar strong {
        color: #0B2340;
    }
    /* 사이드바 하단 정보 박스 */
    .sidebar-info {
        background: rgba(0, 0, 0, 0.18);
        border-radius: 12px;
        padding: 10px 12px;
        font-size: 0.78rem;
        color: #E3EDFF;
        margin-top: 40px;  /* 아래쪽으로 여유 있게 내리기 */
        line-height: 1.4;
    }
    .sidebar-info-title {
        font-weight: 700;
        margin-bottom: 4px;
        color: #FFFFFF;
    }
    </style>""", unsafe_allow_html=True)

    # 다크 모드가 켜져 있을 때 추가 스타일 오버레이 (가독성 위주)
    if st.session_state.get("dark_mode"):
        st.markdown(
            """
            <style>
            .stApp {
                background: #020617;
                color: #E5E7EB;
            }
            section[data-testid="stSidebar"] {
                background: linear-gradient(180deg,#020617 0%,#020617 50%,#020617 100%);
            }
            .mck-card, .stDataFrame, div[data-testid="metric-container"] {
                background-color: #020617;
                border-color: #4B5563;
                color: #E5E7EB;
            }
            .table-summary-bar {
                background: #020617;
                border-color: #4B5563;
                color: #E5E7EB;
            }
            .table-summary-bar strong {
                color: #FFFFFF;
            }
            h1, h2, h3, label, .hero-title, .hero-subtitle {
                color: #F9FAFB !important;
            }
            /* 다크모드에서 슬로건 카드 배경도 어둡게 */
            .hero-card {
                background: #020617;
                border-color: #4B5563;
            }
            .hero-pill {
                background: rgba(147,197,253,0.1);
                color: #BFDBFE;
            }
            /* 입력/라벨 계열 텍스트 색상 보정 */
            div[data-testid="stSelectbox"] label p,
            div[data-testid="stDateInput"] label p,
            div[data-testid="stTextInput"] label p,
            div[data-testid="stCheckbox"] p,
            div[data-baseweb="radio"] + div p,
            div[data-testid="stMarkdownContainer"] p {
                color: #E5E7EB !important;
            }
            /* 기간 선택 안내, Enable Predictive Analytics 등 일반 텍스트 */
            p, span {
                color: #E5E7EB;
            }
            a {
                color: #93C5FD;
            }
            .stButton>button, .stDownloadButton>button {
                border-color: #4BA3FF;
                background: linear-gradient(135deg,#4BA3FF,#1F5FBF);
            }
            </style>
            """,
            unsafe_allow_html=True,
        )
    try:
        # ==========================================
        # [NEW] 사이드바 UI 구조 전면 수정
        # ==========================================
        with st.sidebar:
            logo = get_cached_logo()
            if logo: st.image(logo, use_container_width=True) 
            st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

            # 1. HOME 버튼 (커스텀 스타일 적용)
            st.markdown('<div class="sidebar-home">', unsafe_allow_html=True)
            if st.button("HOME", use_container_width=True):
                st.session_state.view_mode = 'list'; st.session_state.ts_limit = 100; st.session_state.tbl_limit = 100
                st.session_state.menu_selection = "🚀 Top Growth Tables"; st.session_state.manual_search_run = False; st.session_state.pop_search_run = False
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

            st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

            # 2. User Card (아바타 + ID + 로그아웃)
            u_id = st.session_state.user_id
            u_initial = u_id[0].upper() if u_id else ""
            st.markdown(f"""
            <div class="user-card">
                <div class="user-avatar">{u_initial}</div>
                <div>
                    <div style="font-weight:700; font-size:15px; color:#ffffff;">{u_id}</div>
                    <div class="user-logout">Logged in</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            if st.button("Log out", use_container_width=True):
                cookie_manager.delete("auth_token", key="delete_auth_token")
                st.session_state.logout_requested = True
                st.session_state.logged_in = False
                st.rerun()
                
            st.divider() 

            # 3. Database Selection (라디오 + 셀렉트박스 조합)
            # [수정] 이모지 변경: 💾 -> 🗄️
            st.markdown("### 🗄️ DATABASE")
            
            # [수정] 목록 선택/직접 입력 한 줄 배치 (horizontal=True)
            sid_method = st.radio("SID 선택 방식", ("목록 선택", "직접 입력"), key="sid_method", label_visibility="collapsed", horizontal=True)
            
            selected_sid = ""
            if sid_method == "목록 선택":
                sid_list = get_cached_sid_list()
                if not sid_list: 
                    st.error("DB 연결 불가")
                    sid_list = ["N/A"]
                
                # 기본값 설정 로직 유지
                default_target = "PCBSADG"
                default_ix = sid_list.index(default_target) if default_target in sid_list else (sid_list.index("PCBS") if "PCBS" in sid_list else 0)
                selected_sid = st.selectbox("SID", sid_list, index=default_ix, label_visibility="collapsed")
            else:
                selected_sid = st.text_input("SID", label_visibility="collapsed")

            # [중요] SID 변경 시 상태 초기화 로직 (UI 변경되어도 유지 필수)
            if st.session_state.last_sid != selected_sid:
                st.session_state.ts_limit = 100; st.session_state.tbl_limit = 100; st.session_state.view_mode = 'list'; st.session_state.last_sid = selected_sid; st.session_state.manual_search_run = False 

            st.divider()

            # 4. Menu Selection (라디오 버튼 스타일)
            st.markdown("### 📌 Menu")
            menu = st.radio(
                "메뉴 선택", 
                (
                    "🚀 Top Growth Tables", 
                    "Database Management", 
                    "Tablespace Management", 
                    "Table Management", 
                    "DBUSER Management"
                ), 
                key="menu_selection", 
                label_visibility="collapsed"
            )

            # [중요] 메뉴 변경 시 뷰 모드 초기화 로직
            if 'last_menu_check' not in st.session_state: st.session_state.last_menu_check = menu
            if st.session_state.last_menu_check != menu: 
                st.session_state.view_mode = 'list'
                st.session_state.last_menu_check = menu
                st.session_state.manual_search_run = False

            st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

            # 5. 다크 모드 토글
            st.checkbox("🌙 Dark mode", key="dark_mode")

            # 6. Sidebar 하단 정보 박스 (맨 아래 안내 문구)
            st.markdown(
                """
                <div class="sidebar-info">
                    <div class="sidebar-info-title">KJB DB Insight ver 1.0</div>
                    <div>광주은행 DB 용량 현황 및 예측 시스템</div>
                    <div>chany.yoo@kjbank.com</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # 상단 히어로 카드 (공통) – 높이를 줄이고 전체 폭으로
        with st.container():
            today_str = datetime.now().strftime("%Y-%m-%d")
            st.markdown(
                f"""
                <div class="hero-card">
                    <div>
                        <div class="hero-pill">KJB DB Insight · Capacity &amp; Trend Analytics</div>
                        <div style="margin-top:6px;">
                            <div class="hero-title">광주은행 데이터베이스 용량 인사이트</div>
                            <div class="hero-subtitle">주요 DB의 용량 추이와 급등 테이블을 한눈에 모니터링하고, 향후 추세까지 예측합니다.</div>
                        </div>
                    </div>
                    <div class="hero-metrics">
                        <div class="hero-metric-item">
                            <div class="hero-metric-label">오늘 날짜</div>
                            <div class="hero-metric-value">{today_str}</div>
                        </div>
                        <div class="hero-metric-item">
                            <div class="hero-metric-label">선택된 SID</div>
                            <div class="hero-metric-value">{selected_sid if selected_sid else "미선택"}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # 메인 컨텐츠 렌더링 (섹션 배지 제거, 기본 타이틀만 사용)
        if menu == "Database Management":
            render_db_management(selected_sid)
        elif menu == "Tablespace Management":
            render_common_view(selected_sid, "Tablespace")
        elif menu == "Table Management":
            render_common_view(selected_sid, "Table")
        elif menu == "🚀 Top Growth Tables":
            render_top_growth_view(selected_sid)
        elif menu == "DBUSER Management":
            st.markdown("## 데이터베이스 사용자 현황", unsafe_allow_html=True)
            st.info("※ 사용자 현황은 현재 접속된 관리 DB(Repository)의 정보입니다.")
            df_users = get_cached_dataframe(sqls.GET_DB_USERS, params={})
            col1, col2, col3 = st.columns(3)
            col1.metric("총 사용자 수", f"{len(df_users)}명")
            open_users = len(df_users[df_users['ACCOUNT_STATUS'] == 'OPEN']) if not df_users.empty else 0
            col2.metric("활성 사용자 (OPEN)", f"{open_users}명")
            locked_users = len(df_users) - open_users
            col3.metric("비활성/잠김 사용자", f"{locked_users}명")
            st.markdown("<hr style='margin: 20px 0; border-top: 1px solid #e0e0e0;'>", unsafe_allow_html=True)
            search_term = st.text_input("사용자 이름 검색 (엔터):")
            if not df_users.empty and search_term: df_display = df_users[df_users['USERNAME'].str.contains(search_term.upper())]
            else: df_display = df_users
            st.dataframe(df_display, use_container_width=True)
            st.download_button(label="📥 Export to Excel", data=convert_df(df_display), file_name='DB_Users.csv', mime='text/csv')
        st.markdown("""<div class="footer">© Designed & Developed by <b>chany.yoo@kjbank.com</b></div>""", unsafe_allow_html=True)
    except Exception as e: st.error(f"오류가 발생했습니다: {e}")

if __name__ == "__main__":
    if "page" in st.query_params and st.query_params["page"] == "popup": 
        popup_page()
    else:
        # [수정: 로그인 체크 로직 개선]
        if st.session_state.logout_requested:
            st.session_state.logout_requested = False 
            login_page()
        
        elif not st.session_state.logged_in:
            token = cookie_manager.get("auth_token")
            if token:
                st.session_state.logged_in = True
                st.session_state.user_id = token
                st.rerun() 
            else:
                login_page()
        
        else:
            main_dashboard()