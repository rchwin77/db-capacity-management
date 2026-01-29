import streamlit as st
import oracledb

# ----------------------------------------------------
# DB 접속 정보 설정 (python-oracledb 호환성 수정)
# ----------------------------------------------------
@st.cache_resource
def get_db_pool():
    if "database" not in st.secrets:
        st.error("❌ .streamlit/secrets.toml 설정을 찾을 수 없습니다.")
        return None

    db_conf = st.secrets["database"]
    
    try:
        # [수정] threaded=True 및 timeout 옵션 모두 제거 (최신 라이브러리 호환)
        pool = oracledb.create_pool(
            user=db_conf["user"],
            password=db_conf["password"],
            dsn=db_conf["dsn"],
            min=2,      
            max=10,     
            increment=1
        )
        return pool
    except Exception as e:
        print(f"DB Pool Creation Error: {e}") 
        st.error(f"❌ 데이터베이스 연결 풀 생성 실패: {e}")
        return None

def get_connection():
    pool = get_db_pool()
    if pool:
        try:
            conn = pool.acquire()
            try:
                # 연결 상태 확인
                conn.ping()
            except oracledb.Error:
                # 죽은 연결이면 버리고 재할당
                conn = pool.acquire()
            return conn
        except Exception as e:
            st.warning(f"커넥션 확보 실패: {e}")
            return None
    return None