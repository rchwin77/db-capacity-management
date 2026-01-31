# CLAUDE.md - AI Assistant Guide for DB Capacity Management

## Project Overview

This is a **Streamlit-based Oracle database capacity management and monitoring application** developed for Gwangju Bank (광주은행). It provides real-time visualization of database storage usage, tablespace/table capacity trends, predictive analytics, and user account management.

**Primary Purpose:** Monitor and analyze Oracle database capacity across multiple database instances (SIDs), identify storage growth trends, and predict when storage limits may be reached.

## Technology Stack

| Layer | Technology |
|-------|------------|
| **Frontend** | Streamlit 1.x (Python web UI framework) |
| **Visualization** | Altair 4.2.2 (interactive charts), Pandas, NumPy |
| **Database** | Oracle Database (python-oracledb driver) |
| **Session** | extra_streamlit_components (cookie management) |
| **Image** | Pillow (PIL) for logo handling |

### Key Dependencies
```
streamlit
pandas
oracledb
Pillow
altair==4.2.2
numpy
watchdog
extra_streamlit_components
```

## Directory Structure

```
db-capacity-management/
├── CLAUDE.md                  # This file - AI assistant guide
├── V1.7/                      # Stable baseline version
│   ├── app.py                 # Main application (~875 lines)
│   ├── charts.py              # Charting module (note: plural)
│   ├── db_config.py           # Database connection pooling
│   ├── sql_queries.py         # SQL query definitions (correct spelling)
│   ├── requirements.txt       # Python dependencies
│   ├── logo.png               # Branding assets
│   ├── .streamlit/
│   │   └── secrets.toml       # Database credentials (DO NOT COMMIT)
│   └── 프롬프트.txt            # Development notes (Korean)
│
└── V1.8/                      # Active development version
    ├── app.py                 # Main application (~1229 lines, enhanced)
    ├── chart.py               # Charting module (singular - inconsistent naming)
    ├── db_config.py           # Database configuration
    ├── sql_quries.py          # SQL queries (note: typo in filename)
    ├── logo.png               # Branding asset
    └── .streamlit/
        └── secrets.toml       # Database credentials
```

**Active Version:** V1.8 is the current development version with ~40% more features than V1.7.

## Architecture

### Application Flow
```
User Request → Streamlit UI → Session State Check
     ↓                              ↓
Query Params     ←──────────→  View Router (main_dashboard/popup_page)
     ↓                              ↓
SQL Query Selection  ←──────→  Cached Data Fetch (@st.cache_data)
     ↓                              ↓
Oracle DB Pool  ←──────────→  Connection Pool (min:2, max:10)
     ↓
DataFrame Processing → Altair Chart → Streamlit Render
```

### Module Responsibilities

| Module | Purpose | Key Functions |
|--------|---------|---------------|
| `app.py` | Main orchestration, UI, authentication | `main_dashboard()`, `login_page()`, `popup_page()`, `render_*_view()` |
| `db_config.py` | Database connectivity | `get_db_pool()`, `get_connection()` |
| `sql_queries.py` / `sql_quries.py` | SQL query definitions | `GET_SID_LIST`, `GET_TBS_*`, `GET_TBL_*`, `GET_DB_*` |
| `chart.py` / `charts.py` | Data visualization | `draw_advanced_chart()` with forecasting |

### Caching Strategy

```python
@st.cache_resource      # Database pool - persistent across reruns
@st.cache_data(ttl=3600)  # SID list - 1 hour cache
@st.cache_data(ttl=600)   # List data - 10 minute cache
@st.cache_data(ttl=300)   # DataFrame queries - 5 minute cache
```

### Session State Variables

Key state variables used throughout the application:
- `logged_in`, `user_id` - Authentication state
- `ts_limit`, `tbl_limit` - Pagination limits for tablespace/table views
- `last_sid` - Currently selected database
- `view_mode` - Current view (list/detail/trend)
- `menu_selection` - Active menu item
- `dark_mode` - Theme preference
- `fav_sid`, `fav_menu` - User favorites

## Database Schema

### Primary Tables

| Table | Purpose | Key Columns |
|-------|---------|-------------|
| `CAIDB_SEG_SIZE` | Segment/tablespace usage history | `SID`, `LOGTIME`, `TABLESPACE_NAME`, `SEGMENT_NAME`, `MBYTES`, `INDEX_COUNT` |
| `KJBDB_TBS_SIZE` | Database capacity trends | `ORACLE_SID`, `LOGTIME`, `USED_TBS(GB)` |
| `KJBDB_USERS` | Database user accounts | `SID`, `USERNAME`, `ACCOUNT_STATUS`, `EXPIRY_DATE`, `PROFILE` |
| `CQHPN_PINFO_M` | Employee info (name lookup) | `EMPNO`, `EMP_KOR_FLNM` |

### LOGTIME Format
- Format: `YYYYMMDDHH24` (e.g., `2026013106` = 2026-01-31 06:00)
- Always 12-14 digit string representation

## Running the Application

### Prerequisites
1. Python 3.8+
2. Oracle client libraries
3. Network access to Oracle database

### Setup
```bash
# Navigate to version directory
cd V1.8

# Install dependencies
pip install -r ../V1.7/requirements.txt

# Create secrets file (NEVER commit this)
mkdir -p .streamlit
cat > .streamlit/secrets.toml << EOF
[database]
user = "your_user"
password = "your_password"
dsn = "your_oracle_dsn"

[credentials]
mon = "monitor_password"
dba = "dba_password"
EOF

# Run application
streamlit run app.py
```

### URL Routing
- Main dashboard: `http://localhost:8501`
- Popup view: `http://localhost:8501?page=popup&sid=PCBS&target=USERS_TBS&type=Tablespace`

## Code Conventions

### Naming Patterns
- **Functions:** snake_case with descriptive prefixes (`get_`, `render_`, `reset_`)
- **Variables:** snake_case with type suffixes (`_df`, `_sql`, `_key`)
- **Constants:** UPPERCASE (`GET_SID_LIST`, `FORECAST_OPTIONS`)
- **CSS Classes:** kebab-case (`.summary-container`, `.user-card`)

### SQL Query Pattern
```python
# Parameterized queries using named parameters
cursor.execute(query, sid=sid, target=target, s_str=start, e_str=end)
```

### Error Handling Pattern
```python
try:
    conn = pool.acquire()
    cursor = conn.cursor()
    cursor.execute(query, params)
    # process results
except Exception as e:
    st.error(f"Error message: {e}")
finally:
    if cursor: cursor.close()
    if conn: conn.close()
```

### UI Component Pattern
```python
# Session state initialization
if 'variable' not in st.session_state:
    st.session_state.variable = initial_value

# Conditional rendering
if st.session_state.view_mode == 'list':
    render_list_view()
else:
    render_detail_view()
```

## Color Scheme

| Color | Hex | Usage |
|-------|-----|-------|
| Primary Blue | `#004c99`, `#1F5FBF` | Action items, headers |
| Light Blue | `#f0f7ff`, `#4BA3FF` | Backgrounds, gradients |
| Dark Blue | `#051c2c`, `#224F96` | Text, sidebar |
| Success Green | `#5cb85c` | Positive indicators |
| Warning Red | `#d9534f` | Alerts, negative growth |
| Neutral Gray | `#e0e0e0`, `#f9f9f9` | Borders, backgrounds |

## Common Development Tasks

### Adding a New SQL Query
1. Add query constant to `sql_quries.py` with `GET_` prefix
2. Use named parameters (`:sid`, `:target`, etc.)
3. Import in `app.py`: `import sql_quries as sqls`
4. Use as: `sqls.GET_NEW_QUERY`

### Adding a New View
1. Create `render_new_view()` function in `app.py`
2. Add menu item to sidebar navigation
3. Update session state routing logic
4. Apply consistent styling using existing CSS patterns

### Adding Caching
```python
@st.cache_data(ttl=300)  # 5 minute TTL
def get_cached_data(param1, param2):
    # fetch and return data
    pass
```

### Creating Charts
```python
from chart import draw_advanced_chart

draw_advanced_chart(
    df=dataframe,
    title_text="[Target : NAME]",
    chart_type="Line (선)",  # Options: Line, Bar, Area, Scatter
    show_forecast=True,
    forecast_days_val=30,
    forecast_label="30일",
    remaining_gb=100,  # For capacity exhaustion prediction
    is_popup=False
)
```

## Known Issues and Quirks

1. **Filename Typo:** V1.8 uses `sql_quries.py` (misspelled) while V1.7 uses `sql_queries.py`
2. **Module Name Inconsistency:** V1.8 uses `chart.py` while V1.7 uses `charts.py`
3. **Duplicate Dependency:** `altair` appears twice in V1.7 requirements.txt
4. **No Test Suite:** Manual testing only - no pytest or unittest framework
5. **Korean UI:** Application UI is in Korean; code comments mix Korean/English

## Security Considerations

- **NEVER commit** `.streamlit/secrets.toml` - contains database credentials
- Database credentials include `user`, `password`, and connection DSN
- Login credentials stored in `[credentials]` section
- SQL queries use parameterized statements to prevent injection

## Development Guidelines for AI Assistants

### DO
- Use existing patterns when adding new features
- Maintain consistent naming conventions (snake_case)
- Apply same caching strategies for new data fetches
- Use parameterized SQL queries only
- Follow existing error handling patterns
- Test changes manually via Streamlit UI
- Keep both V1.7 and V1.8 in mind when making changes

### DON'T
- Commit secrets.toml or any credentials
- Use raw SQL string formatting (SQL injection risk)
- Break existing caching patterns without good reason
- Add new dependencies without updating requirements.txt
- Ignore the Korean UI context - this is for Korean bank users
- Modify V1.7 unless specifically requested (it's a stable baseline)

### When Modifying Code
1. Always read the file first before editing
2. Understand the existing pattern in the module
3. Preserve indentation (mix of spaces/tabs exists)
4. Korean comments are acceptable where they already exist
5. Keep functions focused and single-purpose
6. Apply consistent error handling

### Performance Considerations
- Use lazy loading patterns (load 100 rows, "View More" for additional)
- Leverage Streamlit caching appropriately
- Connection pooling is already configured (min:2, max:10)
- For large datasets, limit results with ROWNUM

## Quick Reference

### Start Development
```bash
cd V1.8 && streamlit run app.py
```

### File Locations
- Main app: `V1.8/app.py`
- SQL queries: `V1.8/sql_quries.py`
- Charts: `V1.8/chart.py`
- DB config: `V1.8/db_config.py`

### Key Imports in app.py
```python
import sql_quries as sqls
import db_config
import chart as charts
```

---

*Last updated: 2026-01-31*
