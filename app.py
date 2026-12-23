import html
import io
import re
from datetime import datetime, timedelta, timezone

import pandas as pd
import streamlit as st

st.set_page_config(page_title="T2 환승부 잡지 (비상용)", layout="wide")

KST = timezone(timedelta(hours=9))
PAX_SITE = "https://t2-pax-magazine.streamlit.app/"
LIVE_SITE = "https://live-magazine-t2.streamlit.app/"
AIRPORT_SITE = "https://www.airport.kr/ap_ko/872/subview.do"
DL_FLIGHTS = ["DL027", "DL189", "DL173", "DL159", "DL197", "DL171"]
DAY_NAMES = ["어제", "오늘", "내일"]
ROUTE_OPTIONS = ["한글+영어 (혼합)", "한글 (도시명)", "영어 (쓰리코드)"]
TINT_OPTIONS = ["없음", "항공사별", "첨두시간 (16~18시)"]

# --- [공통 디자인] ---
st.markdown("""
    <style>
    [data-testid="stToolbarActions"] { display: none !important; }
    [data-testid="stHeader"] { background: transparent !important; pointer-events: none; }
    [data-testid="stHeader"] button { pointer-events: auto; }
    [data-testid="stMain"] { overflow-x: hidden; }
    .stApp button[kind="primary"], .stApp button[data-testid="stBaseButton-primary"] { background: #1E3A8A !important; border-color: #1E3A8A !important; color: #fff !important; }
    .stApp button[kind="primary"]:disabled, .stApp button[data-testid="stBaseButton-primary"]:disabled { background: #9aa5c4 !important; border-color: #9aa5c4 !important; }
    .stApp button[data-testid="stBaseButton-segmented_controlActive"], .stApp button[data-variant="segmented_control"][aria-checked="true"] { background: #1E3A8A !important; border-color: #1E3A8A !important; color: #fff !important; }

    .em-bar { background: #9a3412; color: #fff; width: 100vw; margin-left: calc(50% - 50vw); box-sizing: border-box; padding: 14px 64px 14px 24px; display: flex; flex-wrap: wrap; gap: 10px 24px; align-items: center; justify-content: center; font-size: 16px; }
    .em-bar.slim { padding: 9px 64px 9px 24px; font-size: 15px; }
    .em-bar a { display: inline-block; padding: 9px 16px; border-radius: 8px; border: 1px solid #fff; font-size: 15px; font-weight: 700; text-decoration: none !important; color: #fff !important; }
    .em-bar a.main { background: #fff; color: #9a3412 !important; }
    .em-links { display: flex; flex-wrap: wrap; gap: 8px; }

    .pg-title { text-align: center; font-size: 32px; font-weight: 700; margin-top: 28px; line-height: 1.3; }
    .pg-lead { text-align: center; color: #5b6270; font-size: 16px; margin-bottom: 10px; }
    .step-h { font-weight: 700; font-size: 18px; display: flex; align-items: center; gap: 10px; margin-top: 16px; padding-bottom: 22px; }
    .step-h .num { width: 28px; height: 28px; border-radius: 50%; background: #31333f; color: #fff; font-size: 15px; display: inline-flex; align-items: center; justify-content: center; }
    .ok-box { border: 1px solid #a7d7c0; background: #f1fbf6; border-radius: 10px; padding: 12px 16px; color: #065f46; }
    .bad-box { border: 1px solid #fda4af; background: #fff1f2; border-radius: 10px; padding: 12px 16px; color: #9f1239; }
    .ok-box, .bad-box { margin-bottom: 14px; }
    .ok-box .r, .bad-box .r { display: flex; justify-content: space-between; gap: 14px; padding: 2px 0; }
    .ok-box .r span, .bad-box .r span { word-break: break-all; }
    .ok-box .r b { white-space: nowrap; }
    .ok-box .s { font-size: 13px; }
    .how-box { background: #f0f7ff; border-radius: 10px; padding: 12px 16px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 14px; }
    .how-box a { padding: 9px 16px; border-radius: 8px; background: #fff; border: 1px solid #3b82f6; color: #1E3A8A !important; font-weight: 700; text-decoration: none !important; }
    .need { text-align: center; color: #5b6270; font-size: 14px; }

    .st-key-tools label, .st-key-tools2 label { font-weight: 700; }
    .miss-box { background: #fff7ed; border: 1px solid #fdba74; border-radius: 8px; padding: 8px 16px; color: #7c2d12; margin: 6px 0; }
    .total-banner { background: #f0f7ff !important; border: 1px solid #3b82f6; border-radius: 8px; padding: 9px 16px; color: #1E3A8A; font-weight: 700; font-size: 18px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 4px 20px; margin: 6px 0; }
    .total-banner .c { color: #31333f; font-size: 16px; }
    .total-banner .d { font-size: 16px; }
    .merged-table { width: 100%; border-collapse: collapse; text-align: center; font-family: sans-serif; margin-bottom: 0 !important; }
    .merged-table th { background: #f8f9fa !important; border: 1px solid #dee2e6 !important; padding: 5px 2px; font-weight: bold; white-space: nowrap; }
    .merged-table td { -webkit-print-color-adjust: exact; print-color-adjust: exact; border: 1px solid #dee2e6 !important; padding: 4px 2px; vertical-align: middle; font-weight: bold !important; }
    .merged-table tr.hr td { border-top: 2px solid #1E3A8A !important; }
    .sum-cell { color: #1E3A8A; background: #fff !important; }
    .print-row { display: flex; flex-direction: row; gap: 15px; width: 100%; }
    .print-col { flex: 1; min-width: 0; }
    .side-h { text-align: center; font-size: 18px; font-weight: 700; margin: 6px 0; }
    @media (max-width: 760px) { .print-row { flex-direction: column; } .print-col { overflow-x: auto; } }

    @media print {
        header, footer, [data-testid="stSidebar"], [data-testid="stHeader"], [data-testid="stToolbar"], iframe, .em-bar, .st-key-tools, .st-key-tools2 { display: none !important; }
        html, body { height: auto !important; min-height: auto !important; padding: 0 !important; margin: 0 !important; }
        .appview-container, .main, .block-container, .element-container { padding-top: 0 !important; margin-top: 0 !important; padding-bottom: 0 !important; margin-bottom: 0 !important; }
        div[data-testid="stVerticalBlock"] { gap: 0 !important; }
        body { zoom: 75%; }
        .print-row { display: flex !important; flex-direction: row !important; }
        table { page-break-inside: auto; }
        tr { page-break-inside: avoid; page-break-after: auto; }
        thead { display: table-header-group; }
        @page { size: A4; margin: 12mm 10mm !important; }
        @page :first { margin-top: 0mm !important; }
    }
    </style>
""", unsafe_allow_html=True)

# --- [파일 읽기 도구] ---
def clean_flight_no(val):
    if pd.isna(val): return ""
    val = str(val).strip().replace(" ", "").upper()
    match = re.match(r'([A-Z]+)(\d+)', val)
    if match: 
        airline = match.group(1)
        num = int(match.group(2))
        return f"{airline}{num:03d}"
    return val

FLIGHT_NO_RE = re.compile(r"^([A-Z]{2}|[A-Z]\d|\d[A-Z])\d{1,4}[A-Z]?$")  # 앞 두 글자에 영문이 꼭 있어야 함

def is_valid_flight(val):
    """편명처럼 생긴 값만 True (예: KE036, OZ1153). 빈칸·합계 줄·'TOTAL' 등은 False"""
    return bool(FLIGHT_NO_RE.match(str(val).strip().upper())) if not pd.isna(val) else False

def sheet_date_score(name, target_date_str):
    """시트 이름이 저장할 날짜와 맞는 정도. 3: 월+일 일치, 2: 일만 일치, 0: 날짜 아님"""
    s = str(name).strip()
    if not target_date_str or s.lower().startswith("sheet"): return 0
    y, m, d = (int(x) for x in target_date_str.split("-"))
    nums = [int(x) for x in re.findall(r"\d+", s)]
    if not nums: return 0
    digits = re.sub(r"\D", "", s)
    if digits in {f"{y}{m:02d}{d:02d}", f"{y % 100:02d}{m:02d}{d:02d}", f"{m:02d}{d:02d}", f"{m}{d:02d}"}: return 3
    if len(nums) >= 2 and nums[-2] == m and nums[-1] == d: return 3
    if len(nums) == 1 and nums[0] == d: return 2
    return 0

def pick_sheet(sheets, target_date_str, sheet_note):
    """여러 시트 중 저장할 날짜 시트를 고름. 못 찾으면 맨 마지막 시트"""
    names = list(sheets.keys())
    if not names: return None
    if len(names) == 1: return sheets[names[0]]
    scores = [sheet_date_score(n, target_date_str) for n in names]
    best = max(scores)
    if best > 0:
        name = [n for n, sc in zip(names, scores) if sc == best][-1]
        sheet_note.append(f"{name} 시트")
    else:
        name = names[-1]
        sheet_note.append(f"날짜 시트 없음 → {name} 시트")
    return sheets[name]

def smart_read(file, target_date_str=None, sheet_note=None):
    filename = file.name.lower()
    df = None
    if sheet_note is None: sheet_note = []
    try:
        if filename.endswith('.csv'):
            encodings = ['utf-8', 'cp949', 'euc-kr', 'utf-16', 'utf-8-sig']
            for enc in encodings:
                try:
                    file.seek(0)
                    df = pd.read_csv(file, encoding=enc)
                    break
                except: pass
        elif filename.endswith('.xls'):
            try:
                file.seek(0)
                df = pick_sheet(pd.read_excel(file, engine='xlrd', sheet_name=None), target_date_str, sheet_note)
            except:
                try:
                    file.seek(0)
                    raw_data = file.read()
                    for enc in ['cp949', 'euc-kr', 'utf-8']:
                        try:
                            html_str = raw_data.decode(enc)
                            dfs = pd.read_html(io.StringIO(html_str))
                            if dfs: 
                                df = dfs[0]
                                break
                        except: pass
                except: pass
        else:
            file.seek(0)
            df = pick_sheet(pd.read_excel(file, engine='openpyxl', sheet_name=None), target_date_str, sheet_note)
    except:
        try:
            file.seek(0)
            df = pick_sheet(pd.read_excel(file, sheet_name=None), target_date_str, sheet_note)
        except: return None
        
    if df is None or df.empty: return None
    all_data = [df.columns.tolist()] + df.values.tolist()
    header_idx = -1
    for i, row in enumerate(all_data[:20]):
        row_str = "".join([str(x).upper() for x in row])
        if 'FLT' in row_str or '편명' in row_str or 'FLIGHT' in row_str:
            header_idx = i
            break
            
    if header_idx > 0:
        new_header = all_data[header_idx]
        new_data = all_data[header_idx+1:]
        df = pd.DataFrame(new_data, columns=new_header)
        
    df.columns = [str(c) if pd.notna(c) else f"Unnamed_{i}" for i, c in enumerate(df.columns)]
    return df

def parse_dl_pax(df):
    if df is None or df.empty: return None
    
    all_rows = [df.columns.tolist()] + df.values.tolist()
    pax_row_idx = -1
    pax_row_data = []
    header_row_data = []
    
    for i, row in enumerate(all_rows):
        for cell in row:
            if str(cell).replace(" ", "").strip() == '환승객':
                pax_row_idx = i
                pax_row_data = row
                break
        if pax_row_idx != -1: break
        
    if pax_row_idx != -1:
        header_row_data = all_rows[0]
        dl_data = []
        for col_idx, cell in enumerate(header_row_data):
            cell_str = str(cell)
            if 'DL' in cell_str.upper() and re.search(r'DL\s*\d+', cell_str, re.IGNORECASE):
                flt_no = re.search(r'(DL\s*\d+)', cell_str, re.IGNORECASE).group(1).replace(" ", "").upper()
                flt_no = clean_flight_no(flt_no) 
                
                if col_idx < len(pax_row_data):
                    pax_val = str(pax_row_data[col_idx]).replace(",", "").strip()
                    try:
                        pax_count = int(float(pax_val))
                        dl_data.append({'편명': flt_no, '승객수': pax_count})
                    except: pass
        if dl_data:
            return pd.DataFrame(dl_data)
    return None
  
def find_col(df, keywords):
    if df is None or df.empty: return None
    for col in df.columns:
        clean_col = str(col).replace(" ", "").replace("/", "").replace("_", "").replace(".", "").upper()
        for key in keywords:
            if key.upper() in clean_col: return col
    return None
  
def format_route(val, option):
    if pd.isna(val): return ""
    val = str(val).strip()
    
    val = re.sub(r'\([가-힣\s]+\)', '', val).strip()
    match = re.search(r'(.*?)\s*\(([A-Za-z0-9]+)\)', val)
    
    if match:
        city = match.group(1).split('/')[0].strip() 
        code = match.group(2).strip().upper()       
        
        if code == "HND":
            city = "하네다"
        elif code == "NRT":
            city = "나리타"
            
        if option == "한글 (도시명)": return city
        elif option == "영어 (쓰리코드)": return code
        else: return f"{city}({code})"
            
    if '/' in val: val = val.split('/')[0].strip()
        
    val_upper = val.upper()
    if val_upper == "HND" or "HND" in val_upper:
        if option == "한글 (도시명)": return "하네다"
        elif option == "영어 (쓰리코드)": return "HND"
        else: return "하네다(HND)"
    elif val_upper == "NRT" or "NRT" in val_upper:
        if option == "한글 (도시명)": return "나리타"
        elif option == "영어 (쓰리코드)": return "NRT"
        else: return "나리타(NRT)"
        
    return val

def open_bytes(name, data):
    f = io.BytesIO(data)
    f.name = name
    return f

@st.cache_data(show_spinner=False, max_entries=20, ttl=3600)
def read_pax_file(name, data, date_str):
    """승객수 파일 → (표, 안내, 문제). 표 열: 편명, 승객수, 출발지"""
    cols = ['편명', '승객수', '출발지']
    empty = pd.DataFrame(columns=cols)
    try:
        note = []
        df = smart_read(open_bytes(name, data), date_str, note)
        if df is None: return empty, "", "파일을 열 수 없거나 비어 있음"
        out = parse_dl_pax(df)
        if out is None:
            f_c = find_col(df, ['FLT', '편명', 'FLIGHT'])
            p_c = find_col(df, ['TS', 'PAX', '승객수', 'T/S', 'TTL', 'TOTAL'])
            r_c = find_col(df, ['FROM', 'ROUTE', '출발지'])
            if not f_c or not p_c: return empty, "", "편명·승객수 칸을 찾지 못함"
            out = pd.DataFrame({'편명': df[f_c].apply(clean_flight_no), '승객수': df[p_c]})
            if r_c: out['출발지'] = df[r_c]
        if '출발지' not in out.columns: out['출발지'] = ""
        out = out[out['편명'].apply(is_valid_flight)][cols].reset_index(drop=True)
        out['승객수'] = pd.to_numeric(out['승객수'].astype(str).str.replace(',', '').str.strip(), errors='coerce')
        if out.empty: return empty, "", "편명(예: KE036)을 찾지 못함"
        return out, (note[0] if note else ""), ""
    except Exception:
        return empty, "", "파일을 읽는 중 문제가 생김"

@st.cache_data(show_spinner=False, max_entries=20, ttl=3600)
def read_gate_file(name, data):
    """게이트 파일 → (표, 안내, 문제). 표 열: 편명, 게이트, 시간, 출발지, 출구"""
    cols = ['편명', '게이트', '시간', '출발지', '출구']
    empty = pd.DataFrame(columns=cols)
    try:
        # 게이트 파일은 첫 시트만 읽음
        if name.lower().endswith('.csv'):
            df = smart_read(open_bytes(name, data))
        else:
            df = read_first_sheet(name, data)
        if df is None: return empty, "", "파일을 열 수 없거나 비어 있음"
        found = {
            '편명': find_col(df, ['FLT', '편명', 'FLIGHT']),
            '게이트': find_col(df, ['GN', 'GATE', '게이트', 'G/N']),
            '시간': find_col(df, ['TIME', 'STA', '시간']),
            '출발지': find_col(df, ['FROM', 'ROUTE', '출발지']),
            '출구': find_col(df, ['출구', '입국장', 'EXIT']),
        }
        lack = [k for k in ('편명', '게이트', '시간') if not found[k]]
        if lack: return empty, "", f"{'·'.join(lack)} 칸을 찾지 못함"
        out = pd.DataFrame({k: (df[c] if c else "") for k, c in found.items()})
        out['편명'] = out['편명'].apply(clean_flight_no)
        out = out[out['편명'].apply(is_valid_flight)].reset_index(drop=True)
        if out.empty: return empty, "", "편명(예: KE036)을 찾지 못함"
        out['시간'] = out['시간'].astype(str)
        return out, "", ""
    except Exception:
        return empty, "", "파일을 읽는 중 문제가 생김"

def read_first_sheet(name, data):
    f = open_bytes(name, data)
    try:
        sheets = pd.read_excel(f, sheet_name=None, header=None)
    except Exception:
        return smart_read(open_bytes(name, data))
    if not sheets: return None
    return promote_header(next(iter(sheets.values())))

def promote_header(raw):
    """앞쪽 20줄에서 편명 제목 줄을 찾아 열 이름으로 씀"""
    if raw is None or raw.empty: return None
    rows = raw.values.tolist()
    top = 0
    for i, row in enumerate(rows[:20]):
        line = "".join(str(x).upper() for x in row)
        if 'FLT' in line or '편명' in line or 'FLIGHT' in line:
            top = i
            break
    names = [str(c) if pd.notna(c) else f"Unnamed_{i}" for i, c in enumerate(rows[top])]
    return pd.DataFrame(rows[top + 1:], columns=names)

def build_magazine(pax_tables, gate_tables):
    """승객수와 게이트를 편명으로 합침 → (잡지 표, 게이트를 못 찾은 편 표)"""
    df_p = pd.concat(pax_tables).drop_duplicates('편명')
    df_g = pd.concat(gate_tables).drop_duplicates('편명')
    final = pd.merge(df_g, df_p, on='편명', how='inner', suffixes=('', '_p'))
    blank = final['출발지'].isna() | (final['출발지'].astype(str).str.strip() == "")
    final['출발지'] = final['출발지'].where(~blank, final['출발지_p'])
    miss = df_p[~df_p['편명'].isin(df_g['편명'])]

    busan = 'PUS|김해|부산'
    final = final[~final['출발지'].astype(str).str.contains(busan, case=False, na=False)].copy()
    miss = miss[~miss['출발지'].astype(str).str.contains(busan, case=False, na=False)].copy()

    final['p_val'] = final['승객수'].fillna(0).astype(int)
    final['p_display'] = final['승객수'].apply(lambda v: "" if pd.isna(v) else f"{int(v):,}")
    final['hour'] = final['시간'].str.extract(r'(\d+)')[0].fillna(0).astype(int)
    g_num = pd.to_numeric(final['게이트'], errors='coerce').fillna(0).astype(int)
    exits = final['출구'].astype(str).str.strip().str.upper()
    # 250번 이하는 서편. 게이트가 아직 없으면 출구(A: 서편, B: 동편)로 나눔
    west = ((g_num > 0) & (g_num <= 250)) | ((g_num <= 0) & (exits == 'A'))
    final['구역'] = west.map({True: '서편', False: '동편'})
    final['게이트'] = [str(g) if g > 0 else '-' for g in g_num]
    miss['p_val'] = miss['승객수'].fillna(0).astype(int)
    return final, miss

def generate_table_html(df, title, color, tint, search):
    count = int(df['p_val'].sum()) if not df.empty else 0
    out = f"<div class='print-col'><div class='side-h' style='color:{color};'>{title} ({count:,}명)</div>"
    if df.empty: return out + "<div style='text-align:center; padding:20px; border:1px solid #ddd;'>데이터 없음</div></div>"

    df = df.sort_values('시간').reset_index(drop=True)
    heads = [("예상시간", "14%"), ("시간", "12%"), ("편명", "14%"), ("출발지", "auto"), ("게이트", "11%"), ("승객", "11%"), ("합계", "11%")]
    out += '<table class="merged-table"><thead><tr>'
    out += "".join(f'<th style="width:{w};">{h}</th>' for h, w in heads) + '</tr></thead><tbody>'

    counts = df['hour'].value_counts()
    sums = df.groupby('hour')['p_val'].sum()
    seen = set()
    for _, row in df.iterrows():
        h, flt = row['hour'], str(row['편명'])
        bg = ""
        if search and search in re.sub(r'\D', '', flt[2:]):
            bg = "#FFE94A"
        elif tint == TINT_OPTIONS[1]:
            bg = "#DCEFFD" if flt.startswith("DL") else "#FCE4EC" if flt.startswith("OZ") else ""
        elif tint == TINT_OPTIONS[2]:
            bg = {16: "#E3F3FC", 17: "#FFF8D2", 18: "#FFE6EE"}.get(h, "")
        td = f'<td style="background-color:{bg};">' if bg else '<td>'
        new_hour = h not in seen
        out += '<tr class="hr">' if new_hour and seen else '<tr>'
        cells = ["", row['시간'], flt, row['출발지'], row['게이트'], row['p_display']]
        out += "".join(f"{td}{html.escape(str(c))}</td>" for c in cells)
        if new_hour:
            out += f'<td rowspan="{counts[h]}" class="sum-cell">{sums[h]:,}</td>'
            seen.add(h)
        out += '</tr>'
    return out + '</tbody></table></div>'

# --- [화면 상태] ---
ss = st.session_state
ss.setdefault("view", "upload")
ss.setdefault("day", 1)
ss.setdefault("ver", 0)          # 올리기 칸을 새로 그릴 때 올라가는 번호
ss.setdefault("kept_pax", [])    # 잡지를 만든 뒤에도 유지되는 파일 (이름, 내용)
ss.setdefault("kept_gate", [])
ss.setdefault("dl", {})

target_date = datetime.now(KST) + timedelta(days=ss.day - 1)
target_str = target_date.strftime("%Y-%m-%d")

def merge_files(kept, uploaded):
    """유지 중인 파일 + 새로 올린 파일. 이름이 같으면 새 파일을 씀"""
    files = dict(kept)
    for f in uploaded or []:
        files[f.name] = f.getvalue()
    return list(files.items())

def file_box(results, show_count):
    good = [r for r in results if not r[3]]
    bad = [r for r in results if r[3]]
    if good:
        rows = ""
        for name, table, note, _ in good:
            extra = f" <span class='s'>({html.escape(note)})</span>" if note else ""
            done = f"{len(table)}편 읽음" if show_count else "읽음"
            rows += f"<div class='r'><span>{html.escape(name)}{extra}</span><b>{done}</b></div>"
        st.markdown(f"<div class='ok-box'>{rows}</div>", unsafe_allow_html=True)
    if bad:
        rows = "".join(f"<div class='r'><span>{html.escape(n)}</span><b>{html.escape(p)}</b></div>" for n, _, _, p in bad)
        st.markdown(f"<div class='bad-box'>{rows}</div>", unsafe_allow_html=True)

def pick_day(i): ss.day = i

def clear_files(which): ss[which] = []

def go_upload():
    ss.view = "upload"

def make_magazine(pax_files, gate_files, dl_values):
    ss.kept_pax, ss.kept_gate, ss.dl = pax_files, gate_files, dl_values
    ss.ver += 1
    ss.view = "result"

def load_tables(pax_files, gate_files, dl_values):
    pax = [(n, *read_pax_file(n, d, target_str)) for n, d in pax_files]
    gate = [(n, *read_gate_file(n, d)) for n, d in gate_files]
    typed = pd.DataFrame([{'편명': k, '승객수': float(v), '출발지': ""} for k, v in dl_values.items() if v],
                         columns=['편명', '승객수', '출발지'])
    # 직접 입력한 값이 파일보다 먼저 쓰임
    pax_tables = ([typed] if not typed.empty else []) + [r[1] for r in pax if not r[3]]
    gate_tables = [r[1] for r in gate if not r[3]]
    return pax, gate, pax_tables, gate_tables

# --- [화면 1: 파일 올리기] ---
def upload_view():
    st.markdown(f"""<style>.stApp .block-container {{ max-width: 720px; padding-top: 0 !important; padding-bottom: 56px; }} .em-bar {{ margin-top: -16px; }}</style><div class='em-bar'><div><b>비상용 잡지입니다.</b> 여기 올린 파일은 저장되지 않고, 실시간 잡지에도 나오지 않습니다.</div><div class='em-links'><a class='main' href='{PAX_SITE}' target='_blank'>승객 수 파일 저장으로</a><a href='{LIVE_SITE}' target='_blank'>실시간 잡지로</a></div></div>""", unsafe_allow_html=True)
    st.markdown("<div class='pg-title'>비상용 환승부 잡지</div><div class='pg-lead'>실시간 잡지가 안 열릴 때, 파일을 올려 바로 만듭니다</div>", unsafe_allow_html=True)

    st.markdown("<div class='step-h'><span class='num'>1</span>어느 날짜 잡지인가요?</div>", unsafe_allow_html=True)
    for i, col in enumerate(st.columns(3)):
        d = datetime.now(KST) + timedelta(days=i - 1)
        col.button(f"{DAY_NAMES[i]} ({d.month}월 {d.day}일)", key=f"day_{i}", type="primary" if ss.day == i else "secondary",
                   use_container_width=True, on_click=pick_day, args=(i,))

    st.markdown("<div class='step-h'><span class='num'>2</span>승객수 파일</div>", unsafe_allow_html=True)
    pax_up = st.file_uploader("메일로 받은 그대로 · 여러 개 가능 (.xls .xlsx .csv)", accept_multiple_files=True, key=f"pax_{ss.ver}")
    pax_files = merge_files(ss.kept_pax, pax_up)
    pax_slot = st.container()
    if ss.kept_pax:
        st.button("승객수 파일 지우고 다시 올리기", key="clear_pax", on_click=clear_files, args=("kept_pax",))

    with st.expander("델타를 사진으로 받았으면 직접 입력", expanded=bool(ss.dl)):
        dl_values = {}
        for start in (0, 3):
            for col, flt in zip(st.columns(3), DL_FLIGHTS[start:start + 3]):
                n = col.number_input(flt, min_value=0, step=1, value=ss.dl.get(flt), placeholder="환승객", key=f"dl_{flt}_{ss.ver}")
                if n: dl_values[flt] = int(n)

    st.markdown("<div class='step-h'><span class='num'>3</span>게이트 파일</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='how-box'><div><b>T2 · 날짜 · 00:00~23:59</b>로 검색한 뒤 엑셀 다운로드</div><a href='{AIRPORT_SITE}' target='_blank'>인천공항 도착편 열기</a></div>", unsafe_allow_html=True)
    gate_up = st.file_uploader("받은 그대로 올리면 됩니다 (.xls .xlsx .csv)", accept_multiple_files=True, key=f"gate_{ss.ver}")
    gate_files = merge_files(ss.kept_gate, gate_up)
    gate_slot = st.container()
    if ss.kept_gate:
        st.button("게이트 파일 지우고 다시 올리기", key="clear_gate", on_click=clear_files, args=("kept_gate",))

    pax, gate, pax_tables, gate_tables = load_tables(pax_files, gate_files, dl_values)
    with pax_slot: file_box(pax, True)
    with gate_slot: file_box(gate, False)

    need = ([] if pax_tables else ["승객수 파일"]) + ([] if gate_tables else ["게이트 파일"])
    st.write("")
    st.button(f"{target_date.month}월 {target_date.day}일 잡지 만들기", type="primary", use_container_width=True, key="make",
              disabled=bool(need), on_click=make_magazine, args=(pax_files, gate_files, dl_values))
    if need:
        st.markdown(f"<div class='need'>{' · '.join(need)}을 올리면 만들 수 있습니다</div>", unsafe_allow_html=True)

# --- [화면 2: 만들어진 잡지] ---
def result_view():
    st.markdown("""<style>
        .stApp .block-container { max-width: 1160px; padding-top: 0 !important; padding-bottom: 40px; }
        .stApp div[data-testid="stVerticalBlock"] { gap: 6px; }
        .em-bar { margin-top: -6px; }
        .st-key-tools { padding-top: 26px; }
        </style><div class='em-bar slim'><div><b>비상용 잡지</b> · 올린 파일로 만든 화면이라 게이트가 바뀌어도 자동으로 고쳐지지 않습니다</div></div>""", unsafe_allow_html=True)

    _, _, pax_tables, gate_tables = load_tables(ss.kept_pax, ss.kept_gate, ss.dl)
    if not pax_tables or not gate_tables:
        go_upload()
        st.rerun()
    final, miss = build_magazine(pax_tables, gate_tables)

    with st.container(key="tools"):
        c1, c2, c3, c4 = st.columns([2.9, 1.7, 2.2, 1.7], vertical_alignment="bottom")
        with c1:
            st.components.v1.html(CAPTURE_HTML.replace("__FILE_DATE__", target_str), height=45)
        search = re.sub(r'\D', '', c2.text_input("편명검색", placeholder="예) 숫자만", key="search"))
        side = c3.segmented_control("보기", ["전체", "동편", "서편"], default="전체", key="side") or "전체"
        c4.button("파일 다시 올리기", use_container_width=True, key="back", on_click=go_upload)
    with st.container(key="tools2"):
        c1, c2 = st.columns([5, 1.7], vertical_alignment="bottom")
        tint = c1.segmented_control("색상", TINT_OPTIONS, default=TINT_OPTIONS[2], key="tint") or TINT_OPTIONS[0]
        with c2.popover("보기 설정", use_container_width=True):
            route = st.radio("출발지 표기 방식", ROUTE_OPTIONS, key="route")
            hours = st.slider("조회 시간대 (시)", 0, 24, (0, 24), key="hours")
            size = st.slider("표 글자 크기 (px)", 10, 17, 13, key="size")

    if not miss.empty:
        names = ", ".join(f"{html.escape(f)} ({p:,}명)" for f, p in zip(miss['편명'], miss['p_val']))
        st.markdown(f"<div class='miss-box'><b>게이트를 못 찾은 {len(miss)}편은 표와 합계에서 빠졌습니다:</b> {names}</div>", unsafe_allow_html=True)
    if final.empty:
        st.error("승객수 파일과 게이트 파일에 같은 편명이 없습니다. 두 파일의 날짜가 같은지 확인해 주세요.")
        return

    final = final[(final['hour'] >= hours[0]) & (final['hour'] <= hours[1])].copy()
    final['출발지'] = final['출발지'].apply(lambda v: format_route(v, route))
    if search and not final['편명'].str[2:].str.replace(r'\D', '', regex=True).str.contains(search).any():
        st.markdown(f"<div class='miss-box'>'{search}'이(가) 들어간 편명이 표에 없습니다</div>", unsafe_allow_html=True)

    def carrier(code): return int(final[final['편명'].str.startswith(code)]['p_val'].sum())
    st.markdown(f"""<div class='total-banner'><span>총 승객수: {int(final['p_val'].sum()):,}명</span>
        <span class='c'>KE {carrier('KE'):,}명 · OZ {carrier('OZ'):,}명 · DL {carrier('DL'):,}명</span>
        <span class='d'>{target_date.strftime('%Y년 %m월 %d일')}</span></div>""", unsafe_allow_html=True)

    tables = ""
    for name, color in (("동편", "#2563EB"), ("서편", "#DC2626")):
        if side in ("전체", name):
            tables += generate_table_html(final[final['구역'] == name], name, color, tint, search)
    fonts = f".merged-table th, .merged-table td {{ font-size: {size}px !important; }} .merged-table td.sum-cell {{ font-size: {size + 1}px !important; }}"
    st.markdown(f"<style>{fonts}</style><div class='print-row'>{tables}</div>", unsafe_allow_html=True)

CAPTURE_HTML = """
                <style>
                body { margin: 0; padding: 0; overflow: hidden; display: flex; gap: 10px; }
                .custom-btn {
                    background-color: white; border: 1px solid #dcdcdc; color: #31333f;
                    padding: 9px 16px; font-size: 15px; font-weight: bold; border-radius: 8px; cursor: pointer;
                    font-family: sans-serif; box-shadow: 0px 1px 3px rgba(0,0,0,0.1);
                }
                .custom-btn:hover { border-color: #1E3A8A; color: #1E3A8A; }
                </style>
                <button class="custom-btn" onclick="window.parent.print()">PDF 저장</button>
                <button class="custom-btn" onclick="takePic()" id="pic-btn">전체 사진으로 저장</button>
                
                <script>
                function takePic() {
                    var btn = document.getElementById('pic-btn');
                    btn.innerText = "캡처 중... 잠시만요!";
                    try {
                        var win = window.parent;
                        var doc = win.document;
                        
                        if (!win.html2canvas) {
                            var script = doc.createElement('script');
                            script.src = "https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js";
                            script.onload = function() { doCap(win, doc, btn); };
                            script.onerror = function() { 
                                alert("라이브러리를 불러올 수 없습니다."); 
                                btn.innerText = "전체 사진으로 저장"; 
                            };
                            doc.head.appendChild(script);
                        } else {
                            doCap(win, doc, btn);
                        }
                    } catch(e) {
                        alert("브라우저 보안 설정으로 인해 캡처가 차단되었습니다.");
                        btn.innerText = "전체 사진으로 저장";
                    }
                }
                
                function doCap(win, doc, btn) {
                    var target = doc.querySelector('.block-container') || doc.querySelector('.main');
                    var hides = doc.querySelectorAll('[data-testid="stSidebar"], header, iframe, .em-bar, .st-key-tools, .st-key-tools2');
                    
                    var appView = doc.querySelector('.appview-container') || doc.querySelector('[data-testid="stAppViewContainer"]');
                    var mainView = doc.querySelector('.main');
                    
                    var oldAppOverflow = appView ? appView.style.overflow : '';
                    var oldAppHeight = appView ? appView.style.height : '';
                    var oldMainOverflow = mainView ? mainView.style.overflow : '';
                    var oldMainHeight = mainView ? mainView.style.height : '';
  
                    var oldTargetPaddingTop = target.style.paddingTop;
                    var oldTargetMarginTop = target.style.marginTop;
                    var oldTargetWidth = target.style.width;
                    var oldTargetMaxWidth = target.style.maxWidth;
  
                    if(appView) { appView.style.overflow = 'visible'; appView.style.height = 'auto'; }
                    if(mainView) { mainView.style.overflow = 'visible'; mainView.style.height = 'auto'; }
  
                    target.style.paddingTop = '10px';
                    target.style.marginTop = '0px';
                    target.style.width = '1100px'; 
                    target.style.maxWidth = '1100px';
  
                    hides.forEach(function(e){ e.dataset.old = e.style.display; e.style.display = 'none'; });
                    
                    setTimeout(function() {
                        win.html2canvas(target, { 
                            scale: 6, 
                            useCORS: true, 
                            backgroundColor: '#ffffff'
                        }).then(function(canvas) {
                            var link = doc.createElement('a');
                            link.download = '__FILE_DATE__.png';
                            link.href = canvas.toDataURL('image/png');
                            link.click();
                        }).catch(function(err) {
                            alert("사진 생성 중 오류가 발생했습니다.");
                        }).finally(function() {
                            if(appView) { appView.style.overflow = oldAppOverflow; appView.style.height = oldAppHeight; }
                            if(mainView) { mainView.style.overflow = oldMainOverflow; mainView.style.height = oldMainHeight; }
                            
                            target.style.paddingTop = oldTargetPaddingTop;
                            target.style.marginTop = oldTargetMarginTop;
                            target.style.width = oldTargetWidth;
                            target.style.maxWidth = oldTargetMaxWidth;
  
                            hides.forEach(function(e){ e.style.display = e.dataset.old || ''; });
                            btn.innerText = "전체 사진으로 저장";
                        });
                    }, 800);
                }
                </script>
"""

if ss.view == "result":
    result_view()
else:
    upload_view()
