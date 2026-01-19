import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import requests
import math
import re
import colorsys
from datetime import datetime
import yfinance as yf
import pytz

# 1. 페이지 설정
st.set_page_config(page_title="Portfolio Dashboard", layout="wide")

# 2. CSS 주입
st.markdown("""
<style>
    @import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css');
    
    /* [전체 배경] */
    .stApp {
        background-color: #0E1117;
        color: #E6E6E6;
        font-family: 'Pretendard', sans-serif;
    }

    /* [Layer 0] Streamlit 기본 헤더 복원 및 고정 */
    header[data-testid="stHeader"] {
        background-color: #0E1117 !important;
        z-index: 10000 !important;
    }

    /* [Layer 1] 전역 헤더 (Fixed) */
    .global-header {
        position: fixed;
        top: 60px; /* Streamlit 헤더 높이만큼 띄움 */
        left: 0; right: 0;
        height: 80px;
        background-color: #0E1117;
        z-index: 9999;
        padding: 10px 3rem;
        border-bottom: 1px solid #30363D;
        display: flex;
        flex-direction: column;
        justify-content: center;
        box-shadow: 0 4px 10px rgba(0,0,0,0.5);
    }
    .main-title { font-size: 32px !important; font-weight: 800; color: #FFFFFF; margin: 0; line-height: 1.2; }
    .top-info { font-size: 15px; color: #8B949E; margin: 0; margin-top: 4px; }

    /* [중요] 본문 상단 여백 확보 */
    .block-container {
        padding-top: 150px !important; 
        padding-bottom: 50px !important;
    }

    /* [Layer 2] 섹션 헤더 (일반 흐름) */
    .sub-title-container {
        display: flex;
        align-items: baseline;
        padding: 15px 0 15px 12px; 
        border-left: 6px solid #7F5AF0;
        margin-top: 20px;
        margin-bottom: 15px;
        border-bottom: 1px solid #21262D;
    }
    .sub-title-text { 
        font-size: 28px; 
        font-weight: 700; 
        color: #FFFFFF; 
        margin-right: 12px;
    }
    .sub-unit {
        font-size: 15px;
        color: #8B949E;
        font-weight: 400;
    }

    /* [핵심] 컨테이너 박스 */
    div[data-testid="stVerticalBlockBorderWrapper"] > div {
        background-color: #161B22 !important;
        border: 1px solid #30363D !important;
        border-radius: 12px !important;
        box-shadow: 0 4px 20px rgba(0,0,0,0.4) !important;
        padding: 20px !important;
    }

    /* 1. 자산배분 요약표 */
    .alloc-table { width: 100%; border-collapse: collapse; }
    .alloc-table td { 
        padding: 16px 12px; border-bottom: 1px solid #21262D; 
        font-size: 18px !important; font-weight: 700; color: #E6E6E6;
    }
    .alloc-label { text-align: center; width: 40%; color: #8B949E; }
    .alloc-val { text-align: right; }
    .alloc-sub { font-size: 16px !important; color: #8B949E; font-weight: 400; margin-left: 8px; }

    /* [Layer 3] 상세 & 원칙 테이블 (일반 흐름) */
    .dark-table { width: 100%; border-collapse: collapse; font-size: 16px; background-color: #161B22; }
    
    .dark-table th { 
        background-color: #161B22; 
        padding: 14px; 
        font-weight: 700; 
        border-bottom: 2px solid #30363D; 
        text-align: center; 
        color: #8B949E;
    }
    
    .dark-table td { 
        padding: 12px; border-bottom: 1px solid #21262D; 
        text-align: center; font-size: 16px !important; color: #E6E6E6;
    }
    .row-subtotal { background-color: #1F242C !important; color: #A5D6FF !important; font-weight: 700; }
    .row-total { background-color: #2D333B !important; color: #FFFFFF !important; font-weight: 800; border-top: 2px solid #7F5AF0; }

    /* 3. 모니터링 카드 */
    .mon-card { 
        text-align: center; 
        width: 100%; 
        background-color: #21262D; 
        border: 1px solid #484F58; 
        border-radius: 12px; 
        padding: 15px; 
        box-shadow: 0 4px 12px rgba(0,0,0,0.5);
        height: 100%;
    }
    .mon-name { font-size: 18px; font-weight: 800; color: #FFFFFF; margin: 0; padding: 5px 0; }
    .mon-hr { margin: 8px 0 !important; border: 0; border-top: 1px solid #484F58; }
    .mon-label { font-size: 13px; color: #8B949E; margin-top: 5px; }
    .mon-price { font-size: 17px; font-weight: 700; color: #FFFFFF; padding-bottom: 5px; }
    .mon-stat { font-size: 15px; font-weight: 700; padding-bottom: 5px; }

    /* 유틸리티 */
    .text-right { text-align: right !important; }
    .plus { color: #4DABF7 !important; } 
    .minus { color: #FF6B6B !important; } 
    .warn { color: #FFD43B !important; } 
    
    /* 매매 원칙 박스 */
    .info-box {
        background-color: #21262D;
        border: 1px solid #30363D;
        border-radius: 8px;
        padding: 20px;
        color: #C9D1D9;
        font-size: 18px !important;
        line-height: 1.6;
    }
</style>
""", unsafe_allow_html=True)

# 3. 데이터 로직 (수동 새로고침 적용)
# [수정] ttl 제거 -> 사용자가 버튼 누를 때만 갱신하거나 앱 재시작시에만 로드
@st.cache_data
def load_data():
    try:
        url = "https://docs.google.com/spreadsheets/d/1jYfCZTj3c8muLpoa0uP7fT0BKx6UJTNDEM4zrej29Dc/export?format=csv&gid=367651295"
        data = pd.read_csv(url)
        data.columns = data.columns.str.strip()
        return data
    except: return pd.DataFrame()

@st.cache_data
def get_principle_date():
    try:
        df = pd.read_csv("투자현황 - Principal.csv", header=None)
        match = re.search(r"투자 원칙_(\d{2}\.\d{2}\.\d{2})", df.to_string())
        if match: return "20" + match.group(1)
        return "2026.01.07"
    except: return "2026.01.07"

# [수정] API 호출 함수들도 캐싱 적용 (과도한 호출 방지)
@st.cache_data(ttl=3600) # 1시간마다 자동 갱신 (또는 수동 버튼으로 초기화)
def get_exchange_rate():
    try:
        df = yf.download("KRW=X", period="1d", progress=False)
        return float(df['Close'].iloc[-1])
    except: return 1468.0

@st.cache_data(ttl=3600)
def get_kaia_price():
    try:
        res = requests.get("https://api.bithumb.com/public/ticker/KAIA_KRW", timeout=3).json()
        return float(res['data']['closing_price']) if res['status'] == '0000' else None
    except: return None

@st.cache_data(ttl=3600)
def get_analysis_data(ticker):
    # yfinance 데이터를 가져오는 부분만 분리하여 캐싱
    if pd.isna(ticker) or str(ticker).strip() in ["-", "None", ""]: return None, None
    try:
        t_str = str(ticker).strip().upper()
        if "KAIA" in t_str: return None, None # KAIA는 별도 처리
        t = f"{t_str.zfill(6)}.KS" if t_str.isdigit() else t_str
        df = yf.Ticker(t).history(period="4mo")
        return df, (not t_str.isdigit() and not t_str.endswith((".KS", ".KQ")) and "-KRW" not in t_str)
    except: return None, None

def get_analysis(ticker, ex_rate):
    # 캐싱된 데이터를 가공하는 로직
    if pd.isna(ticker) or str(ticker).strip() in ["-", "None", ""]: return None, "-", False
    
    t_str = str(ticker).strip().upper()
    if "KAIA" in t_str:
        p = get_kaia_price()
        return (p, "-", False) if p else (None, "Error", False)
    
    df, is_usd = get_analysis_data(ticker) # 캐시된 함수 호출
    
    if df is None or df.empty: return None, "N/A", False
    
    try:
        cp = float(df['Close'].iloc[-1]) * (ex_rate if is_usd else 1)
        pv = df['Close'] * df['Volume']
        v21 = pv.rolling(21).sum() / df['Volume'].rolling(21).sum()
        v50 = pv.rolling(50).sum() / df['Volume'].rolling(50).sum()
        sig = v21 > v50
        status = "⚠️ 추세전환"
        if sig.tail(3).all(): status = "✅ 골든크로스"
        elif not sig.tail(3).any(): status = "❌ 데드크로스"
        return cp, status, is_usd
    except: return None, "Error", False

def safe_fmt(v, f="{:,.0f}"):
    return f.format(v) if pd.notna(v) and v != "" else ""

def adjust_color_darker(hex_color, index, total):
    hex_color = hex_color.lstrip('#')
    r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    shade_factor = 0.85
    r = int(r * shade_factor)
    g = int(g * shade_factor)
    b = int(b * shade_factor)
    idx_factor = 1.0 - (0.15 * (index / max(total, 1)))
    r = int(r * idx_factor)
    g = int(g * idx_factor)
    b = int(b * idx_factor)
    return f'#{r:02x}{g:02x}{b:02x}'

# --- UI 렌더링 ---

# [수정] 사이드바에 수동 새로고침 버튼 추가
with st.sidebar:
    st.markdown("### ⚙️ 설정")
    if st.button("🔄 데이터 새로고침 (Refresh)"):
        st.cache_data.clear() # 캐시 초기화
        st.rerun() # 앱 다시 실행

ex_rate = get_exchange_rate()
kst = pytz.timezone('Asia/Seoul')
now_kst = datetime.now(kst)

st.markdown(f"""
<div class='global-header'>
    <div class='main-title'>🚀 Portfolio Dashboard</div>
    <div class='top-info'>최종 업데이트: {now_kst.strftime('%Y-%m-%d %H:%M:%S')(KST 기준)} | 기준환율: {ex_rate:,.0f}원/$</div>
</div>
""", unsafe_allow_html=True)

df_raw = load_data()
if not df_raw.empty:
    processed = []
    for _, row in df_raw.iterrows():
        cp, stat, is_u = get_analysis(row.get('Ticker'), ex_rate)
        if cp is None: cp = row.get('Manual Price', 0)
        
        qty = 0 if pd.isna(row.get('Quantity')) else float(row.get('Quantity'))
        c_qty = 1 if qty == 0 else qty
        val = float(cp) * (qty if qty != 0 else 1)
        
        if row.get('Category') == '현금성자산':
            prin = val
        else:
            prin = float(row.get('AvgPrice', 0)) * (qty if qty != 0 else 1)
            
        pnl = val - prin
        pnl_pct = (pnl / prin * 100) if prin > 0 else 0
        
        is_coin = row.get('Category') in ['코인', '가상화폐', 'Crypto']
        
        processed.append({
            "Cat": row.get('Category'), "Sub": row.get('Sub-Category'), "Name": row.get('Name'), 
            "Ticker": row.get('Ticker'),
            "Qty": qty, "Price": cp, "Val": val, "Prin": prin, "Stat": stat, 
            "Is_USD": is_u or is_coin, "P&L": pnl, "P&L%": pnl_pct
        })
    
    df = pd.DataFrame(processed)
    total_asset = df['Val'].sum()

    # 1. Portfolio Allocation
    st.markdown("""
    <div class='sub-title-container'>
        <div class='sub-title-text'>Portfolio Allocation</div>
        <div class='sub-unit'>(단위: 백만원, %)</div>
    </div>
    """, unsafe_allow_html=True)
    
    c1, c2 = st.columns([1, 1.2])
    with c1:
        with st.container(border=True):
            html = "<table class='alloc-table'>"
            for cat in ['부동산', '주식', '현금성자산', '코인']:
                v = df[df['Cat'].str.contains(cat if cat!='코인' else '코인|가상화폐')]['Val'].sum()
                pct = (v/total_asset*100) if total_asset else 0
                bg = "rgba(255,255,255,0.03)"
                html += f"<tr style='background-color:{bg}'><td class='alloc-label'>{cat} 자산</td><td class='alloc-val'>{v/1e6:,.0f} <span class='alloc-sub'>({pct:.1f}%)</span></td></tr>"
            
            t_pnl = df['P&L'].sum(skipna=True)
            p_cls = "plus" if t_pnl >= 0 else "minus"
            p_sign = "+" if t_pnl >= 0 else ""
            html += f"<tr><td class='alloc-label'>총 손익</td><td class='alloc-val {p_cls}'>{p_sign}{t_pnl/1e6:,.0f}<span class='alloc-sub'>({p_sign}{t_pnl/(total_asset-t_pnl)*100:.2f}%)</span></td></tr>"
            html += f"<tr style='border-top:2px solid #30363D'><td class='alloc-label' style='color:#FFF; font-size:20px !important'>총 자산</td><td class='alloc-val' style='font-size:22px !important; color:#FFF'>{total_asset/1e6:,.0f}</td></tr></table>"
            st.markdown(html, unsafe_allow_html=True)
    
    with c2:
        with st.container(border=True):
            # [차트 로직]
            CAT_COLORS = {'부동산': '#00A876', '주식': '#E68A00', '현금성자산': '#D93025', '코인': '#4A47A3'}
            ORDER = ['부동산', '주식', '현금성자산', '코인']
            
            df_cat_grp = df.groupby('Cat')['Val'].sum().reindex(ORDER).fillna(0).reset_index()
            df_sub_grp = df.groupby(['Cat', 'Sub'])['Val'].sum().reset_index()
            df_sub_grp['Cat'] = pd.Categorical(df_sub_grp['Cat'], categories=ORDER, ordered=True)
            df_sub_grp = df_sub_grp.sort_values(['Cat', 'Val'], ascending=[True, False])

            cum_val = 0
            cat_bounds = {}
            for i, row in df_cat_grp.iterrows():
                if row['Val'] > 0:
                    start = cum_val
                    end = cum_val + row['Val']
                    cat_bounds[row['Cat']] = (start, end)
                    cum_val = end
            
            cum_val_sub = 0
            sub_bounds = {} 
            for i, row in df_sub_grp.iterrows():
                if row['Val'] > 0:
                    start = cum_val_sub
                    end = cum_val_sub + row['Val']
                    sub_bounds[(row['Cat'], row['Sub'])] = (start, end)
                    cum_val_sub = end

            fig = go.Figure()

            # 1. 왼쪽: 분류 (Category)
            for cat in ORDER:
                row = df_cat_grp[df_cat_grp['Cat'] == cat]
                if not row.empty and row['Val'].values[0] > 0:
                    val = row['Val'].values[0]
                    pct = val / total_asset
                    txt = f"<b>{cat}</b> {val/1e6:,.0f}백만({pct:.1%})"
                    fig.add_trace(go.Bar(
                        x=[1], y=[val], name=cat, orientation='v',
                        marker=dict(color=CAT_COLORS.get(cat, '#555555'), line=dict(width=1, color='rgba(255,255,255,0.1)')),
                        text=txt, textposition='inside', insidetextanchor='middle', textangle=0,
                        textfont=dict(color='white'), constraintext='none',
                        hoverinfo='text', width=0.4
                    ))

            # 2. 오른쪽: 중분류 (Sub-Category)
            for cat in ORDER:
                subs = df_sub_grp[df_sub_grp['Cat'] == cat]
                if not subs.empty:
                    base_color = CAT_COLORS.get(cat, '#555555')
                    count = len(subs)
                    for idx, (_, row) in enumerate(subs.iterrows()):
                        sub_color = adjust_color_darker(base_color, idx, count)
                        val = row['Val']
                        pct = val / total_asset
                        txt = f"<b>{row['Sub']}</b> {val/1e6:,.0f}백만({pct:.1%})"
                        fig.add_trace(go.Bar(
                            x=[1.8], y=[val], name=row['Sub'], orientation='v',
                            marker=dict(color=sub_color, line=dict(width=1, color='rgba(255,255,255,0.1)')),
                            text=txt, textposition='inside', insidetextanchor='middle', textangle=0,
                            textfont=dict(color='white'), constraintext='none',
                            hoverinfo='text', width=0.8 
                        ))

            # 3. 연결선
            shapes = []
            for cat in ORDER:
                if cat in cat_bounds:
                    c_start, c_end = cat_bounds[cat]
                    cat_subs = df_sub_grp[df_sub_grp['Cat'] == cat]
                    if not cat_subs.empty:
                        first_sub = cat_subs.iloc[0]['Sub']
                        s_start = sub_bounds[(cat, first_sub)][0]
                        last_sub = cat_subs.iloc[-1]['Sub']
                        s_end = sub_bounds[(cat, last_sub)][1]
                        
                        shapes.append(dict(type="line", x0=1.2, y0=c_start, x1=1.4, y1=s_start, line=dict(color="#555555", width=1, dash="dot")))
                        shapes.append(dict(type="line", x0=1.2, y0=c_end, x1=1.4, y1=s_end, line=dict(color="#555555", width=1, dash="dot")))

            fig.update_layout(
                height=600,
                xaxis=dict(showticklabels=False, showgrid=False, zeroline=False, visible=False, range=[0.5, 2.5]),
                yaxis=dict(showticklabels=False, showgrid=False, zeroline=False, visible=False),
                barmode='stack',
                showlegend=False,
                margin=dict(l=10, r=10, t=0, b=20),
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#E6E6E6', size=14),
                shapes=shapes
            )
            st.markdown("<div style='height: 5px;'></div>", unsafe_allow_html=True)
            st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

    # 2. Asset Breakdown
    st.markdown("""
    <div class='sub-title-container'>
        <div class='sub-title-text'>Asset Breakdown</div>
    </div>
    """, unsafe_allow_html=True)
    
    with st.container(border=True):
        html = "<table class='dark-table'><thead><tr><th>분류</th><th>중분류</th><th>종목명</th><th>수량</th><th>현재가</th><th>원금</th><th>평가금액</th><th>평가손익</th><th>비중</th><th>상태</th></tr></thead><tbody>"
        
        for cat in df['Cat'].unique():
            c_df = df[df['Cat'] == cat]
            for sub in c_df['Sub'].unique():
                sub_df = c_df[c_df['Sub'] == sub]
                for _, r in sub_df.iterrows():
                    cls = "plus" if r['P&L'] >= 0 else "minus"
                    qty_display = safe_fmt(r['Qty']) if r['Qty'] != 0 else ""
                    pnl_str = safe_fmt(r['P&L'])
                    if r['P&L'] == 0 or pd.isna(r['P&L']): cls, pnl_str = "", "-"
                    html += f"<tr><td>{r['Cat']}</td><td>{r['Sub']}</td><td>{r['Name']}</td><td class='text-right'>{qty_display}</td><td class='text-right'>{safe_fmt(r['Price'])}</td><td class='text-right'>{safe_fmt(r['Prin'])}</td><td class='text-right'>{safe_fmt(r['Val'])}</td><td class='text-right {cls}'>{pnl_str}</td><td>{(r['Val']/total_asset*100):.1f}%</td><td style='color:{'#FF6B6B' if '골든' in r['Stat'] else '#4DABF7' if '데드' in r['Stat'] else '#FFD43B'}'>{r['Stat']}</td></tr>"
                s_val = sub_df['Val'].sum()
                s_prin = sub_df['Prin'].sum()
                s_pnl = s_val - s_prin
                s_pct = s_val / total_asset * 100 if total_asset else 0
                s_cls = "plus" if s_pnl >= 0 else "minus"
                s_pnl_str = safe_fmt(s_pnl)
                if s_pnl == 0: s_cls, s_pnl_str = "", "-"
                html += f"<tr class='row-subtotal'><td colspan='3'>🔹 {sub} 소계</td><td colspan='2'></td><td class='text-right'>{safe_fmt(s_prin)}</td><td class='text-right'>{safe_fmt(s_val)}</td><td class='text-right {s_cls}'>{s_pnl_str}</td><td>{s_pct:.1f}%</td><td>-</td></tr>"
            c_val = c_df['Val'].sum()
            c_prin = c_df['Prin'].sum()
            c_pnl = c_val - c_prin
            c_pct = c_val / total_asset * 100 if total_asset else 0
            c_cls = "plus" if c_pnl >= 0 else "minus"
            c_pnl_str = safe_fmt(c_pnl)
            if c_pnl == 0: c_cls, c_pnl_str = "", "-"
            html += f"<tr class='row-total'><td colspan='3'>🏆 {cat} 합계</td><td colspan='2'></td><td class='text-right'>{safe_fmt(c_prin)}</td><td class='text-right'>{safe_fmt(c_val)}</td><td class='text-right {c_cls}'>{c_pnl_str}</td><td>{c_pct:.1f}%</td><td>-</td></tr>"
        st.markdown(html + "</tbody></table>", unsafe_allow_html=True)

    # 3. Market Monitoring
    st.markdown("""
    <div class='sub-title-container'>
        <div class='sub-title-text'>Market Monitoring</div>
    </div>
    """, unsafe_allow_html=True)
    
    targets = df[df['Stat'].isin(["✅ 골든크로스", "❌ 데드크로스", "⚠️ 추세전환"])].drop_duplicates(subset=['Name'])
    if not targets.empty:
        rows = math.ceil(len(targets) / 4)
        for r in range(rows):
            cols = st.columns(4)
            for c in range(4):
                idx = r * 4 + c
                if idx < len(targets):
                    row = targets.iloc[idx]
                    with cols[c]:
                        ticker_str = f"({row['Ticker']})" if pd.notna(row['Ticker']) and row['Ticker'] != "" else ""
                        p_str = f"{row['Price']:,.0f}원"
                        if row['Is_USD'] and ex_rate > 0:
                            p_str += f" <span style='font-size:13px; color:#8B949E'>(${row['Price']/ex_rate:,.2f})</span>"
                        cls = "plus" if "✅" in row['Stat'] else "minus" if "❌" in row['Stat'] else "warn"
                        st.markdown(f"""
                        <div class="mon-card">
                            <div class="mon-name">{row['Name']} <span style="font-size:14px; color:#888; font-weight:400;">{ticker_str}</span></div>
                            <hr class="mon-hr">
                            <div class="mon-label">현재가</div>
                            <div class="mon-price">{p_str}</div>
                            <div class="mon-label">상태</div>
                            <div class="mon-stat {cls}">{row['Stat']}</div>
                        </div>
                        <div style="height: 15px;"></div> 
                        """, unsafe_allow_html=True)

    # 4. Strategic Principles
    principle_date = get_principle_date()
    st.markdown(f"""
    <div class='sub-title-container'>
        <div class='sub-title-text'>Strategic Principles</div>
        <div class='sub-unit'>({principle_date} 기준)</div>
    </div>
    """, unsafe_allow_html=True)
    
    with st.container(border=True):
        t_map = {"부동산": 50.5, "주식": 9.1, "현금성자산": 5.5, "코인": 35.0}
        html = "<table class='dark-table'><thead><tr><th>자산군</th><th>현재 비율</th><th>목표 비율</th><th>괴리율</th><th>비고</th></tr></thead><tbody>"
        for cat, tgt in t_map.items():
            v = df[df['Cat'].str.contains(cat if cat!='코인' else '코인|가상화폐')]['Val'].sum()
            pct = (v/total_asset*100) if total_asset else 0
            gap = pct - tgt
            cls = "plus" if gap > 0 else "minus"
            note = "금액 고정" if cat=='부동산' else ("비중 확대 필요" if gap < 0 else "비중 축소 필요")
            html += f"<tr><td>{cat}</td><td>{pct:.1f}%</td><td>{tgt:.1f}%</td><td class='{cls}'>{gap:+.1f}%p</td><td>{note}</td></tr>"
        st.markdown(html + "</tbody></table>", unsafe_allow_html=True)
        
        st.markdown("""
        <div class="info-box">
        <strong>📌 매매 원칙 가이드</strong><br>
        • <b>매수 (BUY)</b>: 21-VWMA(거래량가중평균 이동평균선)가 50-VWMA(거래량가중평균 이동평균선) 상향 돌파 (<span style='color:#4DABF7'>✅ 골든크로스</span>) + 3일 유지 시 분할 매수<br>
        • <b>매도 (SELL)</b>: 21-VWMA(거래량가중평균 이동평균선)가 50-VWMA(거래량가중평균 이동평균선) 하향 돌파 (<span style='color:#FF6B6B'>❌ 데드크로스</span>) + 3일 유지 시 매도 검토<br>
        • <b><span style='color:#FFD43B'>⚠️ 추세전환</span></b>: 최근 3일 내 신호 교차 발생으로 방향성 탐색 중
        </div>
        """, unsafe_allow_html=True)

else:
    st.error("데이터 로드에 실패했습니다.")