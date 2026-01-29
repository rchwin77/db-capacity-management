import streamlit as st
import pandas as pd
import altair as alt
import numpy as np
from datetime import datetime, timedelta

# [수정] force_start_date, force_end_date 파라미터 추가
def draw_advanced_chart(df, title_text, chart_type, show_forecast, forecast_days_val, forecast_label, remaining_gb=0, is_popup=False, force_start_date=None, force_end_date=None):
    """
    데이터프레임을 받아 Altair 차트와 요약 정보를 그리는 함수
    (is_popup=True일 경우, 브라우저 메모리 절약을 위해 인터랙티브 기능을 끕니다.)
    force_start_date, force_end_date: 요약 박스에 표시할 분석 기간을 강제로 지정합니다.
    """
    # 날짜 형식 변환 및 정렬
    df['LOGTIME'] = pd.to_datetime(df['LOGTIME'], format='%Y%m%d%H%M')
    df = df.sort_values('LOGTIME')
    
    # GB 단위 컬럼 처리
    if 'TOTAL_MB' in df.columns:
        df['TOTAL_GB'] = df['TOTAL_MB'] 
    elif 'TOTAL_GB' not in df.columns:
        df['TOTAL_GB'] = 0

    # 차분 계산
    df['DIFF_GB'] = df['TOTAL_GB'].diff().fillna(0) 

    primary_color = '#004c99'   
    grid_color = '#e0e0e0'      

    # 툴팁 설정
    tooltip_config = [
        alt.Tooltip('LOGTIME', format='%Y-%m-%d %H:%M', title='일시'), 
        alt.Tooltip('TOTAL_GB', format=',.2f', title='용량(GB)'),
        alt.Tooltip('DIFF_GB', format='+.2f', title='증감(GB)')
    ]

    # 기본 차트 베이스 설정
    base = alt.Chart(df).encode(
        x=alt.X('LOGTIME', axis=alt.Axis(
            format='%Y-%m-%d %H:%M', 
            title=title_text,             
            titleFontSize=16, titleFontWeight='bold', titlePadding=20,
            grid=False, domain=False, tickSize=0 
        )),
        y=alt.Y('TOTAL_GB', title='사용 용량(GB)', scale=alt.Scale(zero=False), axis=alt.Axis(
            grid=True, gridColor=grid_color, gridDash=[3, 3], 
            domain=False, tickSize=0 
        ))
    )

    # 차트 유형 그리기
    if chart_type == "Line (선)":
        main_line = base.mark_line(interpolate='monotone', color=primary_color, strokeWidth=3)
        points = base.mark_circle(size=60, color=primary_color, stroke='white', strokeWidth=2, opacity=1)
        actual_chart = alt.layer(main_line, points)
        
    elif chart_type == "Bar (막대)":
        actual_chart = base.mark_bar(width=15, color=primary_color, opacity=0.8)
        
    elif chart_type == "Area (영역)":
        area_fill = base.mark_area(interpolate='monotone', color=primary_color, opacity=0.3)
        area_line = base.mark_line(interpolate='monotone', color=primary_color, strokeWidth=2)
        actual_chart = alt.layer(area_fill, area_line)
        
    elif chart_type == "Scatter (점)":
        actual_chart = base.mark_circle(size=80, color=primary_color, opacity=0.7, stroke='white', strokeWidth=1)
    
    hover_layer = base.mark_circle(size=1000, opacity=0).encode(tooltip=tooltip_config)
    final_chart = alt.layer(actual_chart, hover_layer)

    # 예측 분석 로직
    if show_forecast and len(df) > 1:
        df['date_ordinal'] = df['LOGTIME'].map(pd.Timestamp.toordinal)
        z = np.polyfit(df['date_ordinal'], df['TOTAL_GB'], 1)
        p = np.poly1d(z)
        growth_per_day = z[0]

        last_date = df['LOGTIME'].max()
        future_dates = [last_date + timedelta(days=x) for x in range(1, forecast_days_val + 1, max(1, forecast_days_val // 100))]
        target_date = last_date + timedelta(days=forecast_days_val)
        if target_date not in future_dates: future_dates.append(target_date)

        future_values = p([d.toordinal() for d in future_dates])
        forecast_df = pd.DataFrame({'LOGTIME': future_dates, 'TOTAL_GB': future_values, 'Type': ['예측'] * len(future_dates)})

        forecast_line = alt.Chart(forecast_df).mark_line(strokeDash=[4, 4], color='#00a3e0', strokeWidth=2).encode(
            x='LOGTIME', y='TOTAL_GB', tooltip=['LOGTIME', alt.Tooltip('TOTAL_GB', format=',.2f', title='예측 용량(GB)')]
        )
        
        final_chart = alt.layer(actual_chart, forecast_line, hover_layer).resolve_scale(y='shared')
        
        predicted_val = future_values[-1]
        full_prediction_msg = ""
        
        if remaining_gb > 0:
            if growth_per_day > 0:
                days_left = remaining_gb / growth_per_day
                full_date = last_date + timedelta(days=days_left)
                full_prediction_msg = f"<br><span style='color:#d9534f; font-weight:bold;'>🚨 한계 도달 예측:</span> 약 <strong>{days_left:.1f}일</strong> 후 소진 예상 ({full_date.strftime('%Y-%m-%d')})"
            else:
                full_prediction_msg = "<br><span style='color:#5cb85c; font-weight:bold;'>✅ 상태 양호:</span> 용량이 증가하지 않고 있습니다."
        elif remaining_gb == 0:
             full_prediction_msg = "<br><span style='color:#5f7d95;'>ℹ️ 참고:</span> '분석 옵션'에 잔여 용량(GB)을 입력하면 고갈 시점을 예측합니다."

        st.markdown(f"""<div style='background-color:#ffffff; padding:20px; border-radius:2px; margin-bottom:20px; border: 1px solid #dce0e4; border-left: 4px solid #00a3e0;'>
<div style='color:#051c2c; font-weight:700; font-size:1.1rem; margin-bottom:5px;'>🔮 현재 데이터 기반 예측 분석 ({forecast_label})</div>
<div style='font-size:0.95rem; color:#333;'>
일일 증감: <strong>{growth_per_day:.2f} GB</strong> &nbsp;|&nbsp; 예상 용량: <strong>{predicted_val:.2f} GB</strong>
{full_prediction_msg}
</div>
</div>""", unsafe_allow_html=True)

    # 차트 출력 시 옵션 적용
    # 팝업이 아닐 때만 interactive() 활성화
    chart_obj = final_chart.properties(padding={'left': 10, 'top': 10, 'right': 10, 'bottom': 10})
    
    if not is_popup:
        chart_obj = chart_obj.interactive()
        
    st.altair_chart(chart_obj, use_container_width=True)

    # 하단 요약 통계 박스
    if not df.empty:
        target_name_clean = title_text.replace("[대상 : ", "").replace("]", "")
        db_name_str = st.session_state.get('last_sid', 'UNKNOWN')
        
        # [수정] 분석 기간 텍스트 설정 (강제 지정된 날짜가 있으면 우선 사용)
        data_start_dt = df['LOGTIME'].min()
        data_end_dt = df['LOGTIME'].max()
        
        if force_start_date:
            period_str_start = force_start_date.strftime('%Y-%m-%d')
        else:
            period_str_start = data_start_dt.strftime('%Y-%m-%d')
            
        if force_end_date:
            period_str_end = force_end_date.strftime('%Y-%m-%d')
        else:
            period_str_end = data_end_dt.strftime('%Y-%m-%d')
        
        start_gb = df['TOTAL_GB'].iloc[0]
        end_gb = df['TOTAL_GB'].iloc[-1]
        max_gb = df['TOTAL_GB'].max() 
        diff_val = end_gb - start_gb

        duration_seconds = (data_end_dt - data_start_dt).total_seconds()
        daily_val = diff_val / (duration_seconds / 86400) if duration_seconds > 0 else 0
        
        if diff_val > 0:
            diff_str = f"+ {diff_val:,.2f} GB"
            diff_icon = "🔺"; diff_color = "#d9534f"; bg_color = "#fff5f5"
        elif diff_val < 0:
            diff_str = f"- {abs(diff_val):,.2f} GB"
            diff_icon = "🔻"; diff_color = "#004c99"; bg_color = "#f0f7ff"
        else:
            diff_str = "변동 없음"
            diff_icon = "-"; diff_color = "#666666"; bg_color = "#f9f9f9"

        if daily_val > 0:
            daily_str = f"+ {daily_val:,.2f} GB"
            daily_color = "#d9534f"; daily_icon = "🔺"
        elif daily_val < 0:
            daily_str = f"- {abs(daily_val):,.2f} GB"
            daily_color = "#004c99"; daily_icon = "🔻"
        else:
            daily_str = "0.00 GB"
            daily_color = "#666666"; daily_icon = "-"

        st.markdown(f"""
<style>
.summary-container {{ display: flex; flex-wrap: wrap; background-color: white; border: 1px solid #e0e0e0; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.05); overflow: hidden; margin-top: 15px; margin-bottom: 20px; }}
.summary-item {{ flex: 1; min-width: 200px; padding: 20px; border-right: 1px solid #f0f0f0; display: flex; flex-direction: column; justify-content: center; }}
.summary-item:last-child {{ border-right: none; }}
.summary-label {{ font-size: 0.85rem; color: #888; font-weight: 600; margin-bottom: 8px; display: flex; align-items: center; gap: 5px; }}
.summary-value {{ font-size: 1.3rem; font-weight: 700; color: #333; word-break: break-all; }}
.summary-highlight {{ font-size: 1.3rem; color: {diff_color}; background-color: {bg_color}; padding: 5px 10px; border-radius: 6px; display: inline-block; width: fit-content; }}
</style>
<div class="summary-container">
    <div class="summary-item"><div class="summary-label">📂 분석 대상 (Target)</div><div class="summary-value" style="color: #004c99;">{db_name_str} <span style="color:#333;">[{target_name_clean}]</span></div></div>
    <div class="summary-item" style="flex: 1.5;"><div class="summary-label">📅 분석 기간 (Period)</div><div class="summary-value">{period_str_start} ~ {period_str_end}</div></div>
    <div class="summary-item"><div class="summary-label">📊 총 증가량 (Total Growth)</div><div class="summary-value summary-highlight">{diff_icon} {diff_str}</div></div>
    <div class="summary-item"><div class="summary-label">📅 일평균 증가량 (Daily Avg)</div><div class="summary-value" style="color: {daily_color};">{daily_icon} {daily_str}</div></div>
    <div class="summary-item"><div class="summary-label">📈 최대 사용량 (Peak)</div><div class="summary-value">{max_gb:,.2f} GB</div></div>
</div>
""", unsafe_allow_html=True)