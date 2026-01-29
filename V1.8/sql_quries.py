# sql_queries.py

# ==========================================
# 1. 공통 / 기초 정보 조회
# ==========================================
# DB(SID) 목록 조회
GET_SID_LIST = """
    SELECT SID
    FROM
    (
    SELECT /*+ INDEX(A CAIDB_SEG_SIZE_1IX) */ SID FROM CAIDB_SEG_SIZE A
    WHERE LOGTIME >= TO_CHAR(SYSDATE-1,'YYYYMMDDHH24')
    GROUP BY SID
    )
    ORDER BY SID
"""

# ==========================================
# 2. Tablespace 관리 관련 SQL
# ==========================================
# Tablespace 이름 목록 조회
GET_TBS_NAMES = """
    SELECT DISTINCT TABLESPACE_NAME 
    FROM CAIDB_SEG_SIZE 
    WHERE SID = :sid 
    AND  LOGTIME IN (
    SELECT MAX(LOGTIME) FROM CAIDB_SEG_SIZE WHERE SID=:sid)
    ORDER BY TABLESPACE_NAME
"""

# 특정 Tablespace의 기간별 용량 추이 조회
GET_TBS_TREND = """
    SELECT LOGTIME, ROUND(SUM(MBYTES/1024),0) TOTAL_GB 
    FROM CAIDB_SEG_SIZE 
    WHERE SID = :sid 
    AND TABLESPACE_NAME = :target 
    AND LOGTIME >= :s_str 
    AND LOGTIME <= :e_str 
    GROUP BY LOGTIME
"""

# 데이터가 존재하는 날짜 목록 조회 (내림차순)
GET_TBS_DATES = """
    SELECT DISTINCT LOGTIME 
    FROM CAIDB_SEG_SIZE 
    WHERE SID = :sid 
    AND LOGTIME >='20260101'
    ORDER BY LOGTIME DESC
"""

# 특정 일자의 전체 Tablespace 현황 조회
GET_TBS_ALL_BY_DATE = """
    SELECT TABLESPACE_NAME, ROUND(SUM(MBYTES/1024),0) TOTAL_GB 
    FROM CAIDB_SEG_SIZE 
    WHERE SID = :sid 
    AND LOGTIME = :sel_date 
    GROUP BY TABLESPACE_NAME
    ORDER BY TOTAL_GB DESC
"""

# ==========================================
# 3. Table 관리 관련 SQL
# ==========================================
# Table 이름 목록 조회
GET_TBL_NAMES = """
    SELECT DISTINCT(SEGMENT_NAME) FROM CAIDB_SEG_SIZE WHERE LOGTIME IN (
    SELECT MAX(LOGTIME) FROM CAIDB_SEG_SIZE WHERE SID=:sid)
    AND SID=:sid
"""

# 특정 Table의 기간별 용량 추이 조회
GET_TBL_TREND = """
    SELECT LOGTIME, ROUND(MBYTES/1024,2) "TOTAL_GB" 
    FROM CAIDB_SEG_SIZE 
    WHERE SEGMENT_NAME = :target 
    AND SID = :sid 
    AND LOGTIME >= :s_str 
    AND LOGTIME <= :e_str 
    ORDER BY LOGTIME
"""

# 데이터가 존재하는 날짜 목록 조회 (내림차순)
GET_TBL_DATES = """
    SELECT LOGTIME FROM CAIDB_SEG_SIZE
    WHERE SID = :sid
    AND LOGTIME >='20230101'
    GROUP BY LOGTIME
    ORDER BY LOGTIME DESC
"""

# 특정 일자의 전체 Table 현황 조회
GET_TBL_ALL_BY_DATE = """
    SELECT LOGTIME, SID, OWNER, SEGMENT_NAME "TABLE_NAME", SEGMENT_TYPE, TABLESPACE_NAME, MBYTES, INDEX_COUNT FROM 
     (
    SELECT * FROM CAIDB_SEG_SIZE
    WHERE SID = :sid
    AND LOGTIME = :sel_date
    ORDER BY MBYTES DESC   
    ) WHERE ROWNUM <= 1000
"""

# ==========================================
# 4. DB User 관리 관련 SQL
# ==========================================
# 전체 DB 사용자 현황 조회
GET_DB_USERS = """
   SELECT 
    LOGTIME, 
    SID, 
    USERNAME,
    B.EMP_KOR_FLNM,
    CASE WHEN EXPIRY_DATE <= SYSDATE THEN '만료일 초과 [' || (TRUNC(SYSDATE) - TRUNC(EXPIRY_DATE)) || '] 일 ' END AS EXPRIY_STATUS,
    ACCOUNT_STATUS,
    PASSWORD_CHANGE_DATE,
    CREATED, 
    EXPIRY_DATE,
    LAST_LOGIN,
    PROFILE
   FROM KJBDB_USERS A, 
   CQHPN_PINFO_M B
   WHERE 1=1
   AND SUBSTR(A.USERNAME,3,8) = B.EMPNO
   AND A.LOGTIME IN (SELECT MAX(LOGTIME) FROM KJBDB_USERS WHERE SID='PCBSADG') 
   AND A.ACCOUNT_STATUS NOT LIKE '%LOCKED%'
   AND A.PROFILE NOT IN ('PF_APP_SEC', 'APP_LIMIT') 
   AND 
   (
    A.EXPIRY_DATE < SYSDATE
    ) 
   AND A.USERNAME LIKE 'KJ%' 
   AND A.SID NOT IN ('PBAM','PBAT') 
   ORDER BY A.SID, A.EXPIRY_DATE DESC 
"""

# ==========================================
# 5. Databae(전체) 관리 관련 SQL
# ==========================================
GET_DB_TOTAL_TREND = """
SELECT LOGTIME, "USED_TBS(GB)" TOTAL_GB FROM 
KJBDB_TBS_SIZE 
WHERE 1=1
AND ORACLE_SID LIKE :sid || '%'
AND LOGTIME >= :s_str 
AND LOGTIME <= :e_str 
AND ORACLE_SID NOT LIKE '2%'
AND ORACLE_SID NOT IN ('PCBS3','PCBS4','PHKS3','PHKS4')
"""

#GET_DB_TOTAL_TREND = """
#    SELECT LOGTIME,ROUND(SUM(MBYTES/1024),0) TOTAL_GB 
#    FROM CAIDB_SEG_SIZE 
#    WHERE SID = :sid 
#    AND LOGTIME >= :s_str 
#    AND LOGTIME <= :e_str 
#    GROUP BY LOGTIME
#"""


# ==========================================
# 6. 급등 테이블(Top Growth) 관련 SQL
# ==========================================
# :sid, :s_str, :e_str 파라미터를 모두 사용하도록 작성된 쿼리
GET_TOP_GROWTH_LIST = """
SELECT 
    *
FROM 
(
    SELECT
        TO_CHAR(SYSDATE, 'YYYYMMDD') || '06' BASEDT,
        TO_CHAR(SYSDATE, 'YYYYMMDDHH24') "INPUT_DT",
        "PERIOD",
        SID,
        OWNER,
        SEGMENT_NAME as TABLE_NAME,
        INDEX_COUNT,
        SEGSIZE_INCRE_D "INCRE_SEGSIZE_D(MB)",
        ROUND(CURR_SEGSIZE/1024, 0) "CURR_SEGSIZE(GB)",
        ROUND(PREV_SEGSIZE/1024, 0) "PREV_SEGSIZE(GB)",
        SEGMENT_TYPE,
        TABLESPACE_NAME
    FROM (
        SELECT /*+ USE_NL(BB) */
            AA.OWNER,
            AA.LOGTIME || '-' || BB.LOGTIME "PERIOD",
            BB.SID,
            AA.SEGMENT_NAME,
            AA.INDEX_COUNT,
            AA.SEGMENT_TYPE,
            AA.TABLESPACE_NAME,
            AA."MBYTES" "PREV_SEGSIZE",
            BB."MBYTES" "CURR_SEGSIZE",
            ROUND(BB."MBYTES" - AA."MBYTES", 0) "SEGSIZE_INCRE_D"
        FROM (
            SELECT *
            FROM CAIDB_SEG_SIZE AA
            WHERE 1=1
              AND SID LIKE :sid || '%'
              AND LOGTIME LIKE :s_str || '06' 
        ) AA,
        (
            SELECT *
            FROM CAIDB_SEG_SIZE AA
            WHERE 1=1
              AND SID LIKE :sid || '%'
              AND LOGTIME LIKE :e_str || '06' 
        ) BB
        WHERE 1=1
          AND BB.SID = AA.SID(+)
          AND BB.OWNER = AA.OWNER(+)
          AND BB.SEGMENT_NAME = AA.SEGMENT_NAME(+)
          AND BB.TABLESPACE_NAME = AA.TABLESPACE_NAME(+)
    ) CC
) AAA
WHERE 1=1
  AND TABLE_NAME IS NOT NULL
  AND "INCRE_SEGSIZE_D(MB)" IS NOT NULL
ORDER BY "INCRE_SEGSIZE_D(MB)" DESC
"""