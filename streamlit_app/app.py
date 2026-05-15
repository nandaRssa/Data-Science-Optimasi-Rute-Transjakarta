"""
Smart Transjakarta Route Optimization System - Streamlit Dashboard
"""
import streamlit as st
import sys
import os
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.route_optimizer import (
    get_route_recommendations, get_all_halte_names,
    predict_crowding_level, predict_travel_time,
    get_weather_data, get_graph_stats, get_debug_info,
    validate_graph, print_debug_info, ROUTE_GRAPH,
)

# Debug flag: ?debug=true in URL or STREAMLIT_DEBUG=true env
debug_params = st.query_params.get_all("debug")
debug_enabled = any(v.lower() in ("true", "1") for v in debug_params)
if not debug_enabled:
    debug_enabled = os.environ.get("STREAMLIT_DEBUG", "").lower() in ("true", "1")

st.set_page_config(page_title="Smart Transjakarta Route Optimizer", layout="wide", initial_sidebar_state="expanded")

# ==================== MODERN DARK STYLING ====================
st.markdown("""
<style>
:root {
    --bg: #0a0e1a;
    --surface: #111827;
    --surface-soft: #1f2937;
    --surface-lift: #1e293b;
    --border: #334155;
    --border-strong: #475569;
    --text: #f1f5f9;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --accent-strong: #0ea5e9;
    --success: #10b981;
    --warning: #f59e0b;
    --danger: #ef4444;
    --radius: 20px;
    --radius-sm: 14px;
}

.stApp {
    background: linear-gradient(145deg, #0a0e1a 0%, #0f172a 100%);
    color: var(--text);
}

[data-testid="stSidebar"] {
    background: #0f172a;
    border-right: 1px solid var(--border);
    padding: 1.5rem 0.5rem;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] h4,
[data-testid="stSidebar"] h5,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label {
    color: var(--text);
}

.block-container {
    padding: 1.8rem 2rem;
    max-width: 1300px;
}

div[data-testid="stMetric"] {
    background: #111827;
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    padding: 1rem 1rem;
    box-shadow: 0 1px 2px rgba(0,0,0,0.2), 0 4px 8px rgba(0,0,0,0.1);
    transition: all 0.2s;
}
div[data-testid="stMetric"]:hover {
    border-color: var(--accent);
    box-shadow: 0 8px 20px rgba(56,189,248,0.1);
}
div[data-testid="stMetricLabel"] {
    color: var(--muted);
    font-size: 0.8rem;
    font-weight: 500;
}
div[data-testid="stMetricValue"] {
    color: var(--accent);
    font-size: 1.8rem;
    font-weight: 700;
}

div[data-testid="stSelectbox"] label,
div[data-testid="stSlider"] label {
    color: var(--text);
    font-weight: 500;
    font-size: 0.85rem;
    margin-bottom: 0.2rem;
}
.stSelectbox [data-baseweb="select"] {
    border-radius: var(--radius-sm);
    border-color: var(--border);
    background-color: #1f2937;
}
.stSelectbox [data-baseweb="select"] input {
    color: var(--text);
}

div[data-testid="stButton"] > button {
    border-radius: 40px;
    border: none;
    background: #38bdf8;
    color: #0f172a;
    font-weight: 700;
    padding: 0.6rem 1rem;
    transition: all 0.2s ease;
}
div[data-testid="stButton"] > button:hover {
    background: #0ea5e9;
    transform: translateY(-1px);
    box-shadow: 0 6px 14px rgba(56,189,248,0.3);
}
div[data-testid="stButton"] > button:active {
    transform: translateY(1px);
}
div[data-testid="stButton"] > button:disabled {
    background: #334155;
    color: #94a3b8;
    transform: none;
}

.app-header {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    margin-bottom: 1.5rem;
    padding-bottom: 0.5rem;
    border-bottom: 1px solid #334155;
}
.app-title {
    font-size: 1.8rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    background: linear-gradient(135deg, #38bdf8 0%, #818cf8 100%);
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
    margin: 0;
}
.app-subtitle {
    color: var(--muted);
    font-size: 0.8rem;
    margin-top: 0.2rem;
}
.time-chip {
    background: #1f2937;
    border-radius: 40px;
    padding: 0.3rem 1rem;
    text-align: center;
    border: 1px solid var(--border);
}
.time-chip strong {
    font-size: 1.1rem;
    font-weight: 700;
    color: var(--text);
}

.section-title {
    font-size: 1rem;
    font-weight: 700;
    margin-bottom: 0.8rem;
    color: var(--text);
    display: inline-block;
    padding-bottom: 3px;
    border-bottom: 2px solid var(--accent);
}

.badge {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    background: #1f2937;
    border-radius: 40px;
    padding: 0.2rem 0.8rem;
    font-size: 0.7rem;
    font-weight: 600;
    color: var(--muted);
    border: 1px solid var(--border);
}
.badge-success { background: #064e3b; color: #a7f3d0; border-color: #059669; }
.badge-warning { background: #78350f; color: #fde68a; border-color: #d97706; }
.badge-danger { background: #7f1d1d; color: #fecaca; border-color: #dc2626; }
.badge-blue { background: #1e3a5f; color: #7ab7ef; border-color: #2563eb; }

.route-card {
    background: #1f2937;
    border-radius: var(--radius-sm);
    border: 1px solid var(--border);
    padding: 1rem;
    transition: all 0.2s;
    margin-bottom: 0.8rem;
}
.route-card:hover {
    border-color: var(--accent);
    box-shadow: 0 8px 20px rgba(56,189,248,0.15);
    transform: translateY(-2px);
}
.route-card-selected {
    border-left: 4px solid var(--accent);
    background: #1e293b;
    border-color: var(--accent);
}

.rt-tl {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 4px 0;
}
.rt-tl-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    flex-shrink: 0;
}
.rt-tl-line {
    width: 2px;
    height: 15px;
    margin-left: 3px;
    background: #334155;
}
.rt-tl-label {
    color: #6e7681;
    font-size: 0.65rem;
    text-transform: uppercase;
    letter-spacing: 0.3px;
}
.rt-badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 10px;
    font-size: 0.65rem;
    font-weight: 600;
}
.rt-card {
    background: #1a1d23;
    border: 1px solid #2d3139;
    border-radius: 10px;
    padding: 12px;
    margin: 6px 0;
}
.rt-narrative {
    background: #1a1d23;
    border-left: 3px solid #4fc3f7;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 10px 0;
    font-size: 0.8rem;
    line-height: 1.6;
    color: var(--text);
}
.rt-narrative strong {
    color: #4fc3f7;
}

.sidebar-stat {
    background: #1f2937;
    border-radius: 16px;
    padding: 0.6rem 0.8rem;
    margin-bottom: 0.6rem;
    display: flex;
    align-items: center;
    gap: 0.8rem;
    border: 1px solid var(--border);
}

.notice {
    background: #1f2937;
    border-radius: var(--radius-sm);
    padding: 0.8rem 1rem;
    border: 1px solid var(--border);
    color: var(--text);
    font-size: 0.85rem;
}
.notice-success {
    background: #064e3b;
    border-color: #059669;
    color: #a7f3d0;
}
.notice-error {
    background: #7f1d1d;
    border-color: #dc2626;
    color: #fecaca;
}
.notice-info {
    background: #1e3a5f;
    border-color: #2563eb;
    color: #7ab7ef;
}

.footer {
    margin-top: 2rem;
    text-align: center;
    font-size: 0.7rem;
    color: var(--muted);
    padding-top: 1rem;
}

.stAlert {
    background-color: #1f2937;
    border-color: var(--border);
}
.stSpinner > div {
    border-color: var(--accent);
}
input, textarea {
    background-color: #1f2937 !important;
    color: var(--text) !important;
}
.stExpander details {
    background-color: #1a1d23;
    border: 1px solid #2d3139;
    border-radius: 10px;
}
.stCaption {
    color: #6e7681;
}

.route-journey {
    background: #0f172a;
    border-radius: 10px;
    padding: 8px 12px;
    margin: 6px 0;
    font-size: 0.7rem;
    line-height: 1.5;
    color: #94a3b8;
    border-left: 3px solid #38bdf8;
}

/* Hilangkan garis divider default Streamlit */
hr {
    display: none;
}

/* Style untuk container border */
.stContainer > div:first-child {
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    padding: 1rem;
}
</style>
""", unsafe_allow_html=True)

# ==================== INISIALISASI SESSION STATE ====================
for k in ['search_result', 'selected_route_idx', 'last_search', 'selected_route_data']:
    if k not in st.session_state:
        st.session_state[k] = None

# ==================== HEADER ====================
current_time = datetime.now()
st.markdown(f"""
<div class="app-header">
    <div>
        <h1 class="app-title">Smart Transjakarta Route Optimizer</h1>
        <div class="app-subtitle">Sistem optimasi rute Transjakarta berbasis graph routing dan machine learning</div>
    </div>
    <div class="time-chip">
        Waktu Saat Ini
        <strong>{current_time.hour:02d}:{current_time.minute:02d}</strong>
    </div>
</div>
""", unsafe_allow_html=True)

# ==================== VALIDASI GRAPH ====================
v = validate_graph()
if not v['is_valid']:
    for msg in v['messages']:
        st.warning(msg)
if v['is_dummy']:
    st.error("Graph dummy terdeteksi. Jalankan build_routing_graph.py terlebih dahulu.")

# ==================== LOAD DATA HALTE ====================
try:
    all_halte_names = get_all_halte_names()
    if not all_halte_names:
        st.error("Data halte tidak tersedia.")
        st.stop()
except Exception as e:
    st.error(f"Gagal memuat data halte: {e}")
    st.stop()

# ==================== SIDEBAR ====================
with st.sidebar:
    st.markdown("<h4 style='font-size:0.85rem;font-weight:600;margin-bottom:0.5rem;'>Pengaturan</h4>", unsafe_allow_html=True)
    selected_hour = st.slider("Jam Keberangkatan", 0, 23, datetime.now().hour, format="%d:00")
    
    st.markdown("<h5 style='font-size:0.7rem;color:#8b949e;text-transform:uppercase;margin-top:1rem;'>Statistik Jaringan</h5>", unsafe_allow_html=True)
    try:
        s = get_graph_stats()
        col_a, col_b = st.columns(2)
        with col_a:
            st.metric("Halte Utama", s['total_haltes'])
            st.metric("Koneksi", f"{s['total_connections']:,}")
        with col_b:
            st.metric("Koridor", s['total_corridors'])
            st.metric("Rata-rata Degree", f"{s['avg_connections']:.1f}")
    except:
        st.error("Statistik tidak tersedia")
    
    if debug_enabled:
        with st.expander("Debug"):
            try:
                st.json(get_debug_info())
            except:
                st.error("Debug tidak tersedia")

# ==================== PENCARIAN RUTE ====================
st.markdown("<h3 style='font-weight:600;margin-bottom:0.5rem;'>Pencarian Rute</h3>", unsafe_allow_html=True)
col1, col2, col3 = st.columns([2, 2, 1])
with col1:
    source = st.selectbox("Dari", all_halte_names, key="src")
with col2:
    target = st.selectbox("Ke", all_halte_names, key="tgt")
with col3:
    st.write("")
    search_btn = st.button("Cari Rute", use_container_width=True, type="primary")

# ==================== FUNGSI BANTUAN ====================
def period_label(h):
    if 7 <= h <= 9 or 17 <= h <= 19:
        return "Jam Sibuk"
    if 22 <= h or h <= 2:
        return "Malam"
    return "Normal"

def format_journey_wrap(haltes, max_per_line=5):
    """
    Menampilkan seluruh halte dengan wrap per baris.
    Setiap baris maksimal max_per_line halte.
    Menggunakan panah ke bawah sebagai pemisah antar baris.
    """
    if not haltes:
        return ""
    names = [h.get('name','?') for h in sorted(haltes, key=lambda x: x.get('sequence',0))]
    
    # Jika jumlah halte sedikit, tampilkan dalam satu baris
    if len(names) <= max_per_line:
        return " → ".join(names)
    
    # Bagi menjadi beberapa baris
    lines = []
    for i in range(0, len(names), max_per_line):
        chunk = names[i:i+max_per_line]
        lines.append(" → ".join(chunk))
    
    # Gabungkan dengan panah ke bawah di antara baris
    return "<br> ↓ <br>".join(lines)

def draw_detail(route, label, h):
    st.markdown(f"<h3 style='font-weight:600;margin-top:0.5rem;'>{label}</h3>", unsafe_allow_html=True)
    ns = route.get('num_stops',0)
    et = route.get('estimated_time',0)
    nx = route.get('num_transfers',0)
    d = route.get('total_distance_km')
    ds = f"{d} km" if d else "-"
    c = predict_crowding_level(h)
    qual = route.get('estimation_quality','akurat')
    p = period_label(h)
    
    m1,m2,m3,m4,m5 = st.columns(5)
    with m1: st.metric("Halte", ns)
    with m2: st.metric("Durasi", f"{et} menit")
    with m3: st.metric("Jarak", ds)
    with m4: st.metric("Transfer", nx)
    with m5: st.metric("Kepadatan", c)
    
    st.caption(f"{h:02d}:00 - {p} - Kualitas: {qual}")
    if qual == "kasar":
        st.caption("Peringatan: beberapa segmen menggunakan jarak default")
    
    tb = route.get('time_breakdown',{})
    if tb:
        st.markdown("<h4 style='font-weight:600;margin-top:1rem;'>Rincian Waktu</h4>", unsafe_allow_html=True)
        b1,b2,b3,b4 = st.columns(4)
        with b1: st.metric("Perjalanan", f"{tb['travel_time']} menit")
        with b2: st.metric("Menunggu", f"{tb['waiting_time']} menit")
        with b3: st.metric("Transfer", f"{tb['transfer_time']} menit")
        with b4: st.metric("Total", f"{tb['total']} menit")
    
    st.markdown("---")
    
    haltes = route.get('haltes',[])
    if haltes:
        st.markdown("<h4 style='font-weight:600;'>Urutan Halte</h4>", unsafe_allow_html=True)
        
        journey_html = format_journey_wrap(haltes, max_per_line=6)
        st.markdown(f"""
        <div class="route-journey">
            <div style="font-weight:600; margin-bottom:4px;">Jalur Lengkap:</div>
            {journey_html}
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<h5 style='font-weight:600;margin-top:0.8rem;'>Detail Halte</h5>", unsafe_allow_html=True)
        for hh in haltes:
            sq = hh.get('sequence',0)
            nm = hh.get('name','?')
            dot = "#4fc3f7" if sq == 1 else ("#f85149" if sq == len(haltes) else "#6e7681")
            lb = "AWAL" if sq == 1 else ("TUJUAN" if sq == len(haltes) else "")
            st.markdown(f"""<div class="rt-tl"><div class="rt-tl-dot" style="background:{dot};"></div><div><strong>{sq}.</strong> {nm}</div><div class="rt-tl-label">{lb}</div></div>""", unsafe_allow_html=True)
            if sq < len(haltes):
                st.markdown(f"""<div class="rt-tl-line"></div>""", unsafe_allow_html=True)
    
    st.markdown("---")
    
    corrs = route.get('corridors',[])
    if corrs:
        st.markdown("<h4 style='font-weight:600;'>Rincian Koridor</h4>", unsafe_allow_html=True)
        for i, cr in enumerate(corrs, 1):
            tg = "MULAI" if i == 1 else ("SELESAI" if i == len(corrs) else "TRANSIT")
            bg = "#3fb950" if i == 1 else ("#4fc3f7" if i == len(corrs) else "#f0883e")
            st.markdown(f"""<div class="rt-card" style="padding:8px 12px;margin:4px 0;"><div style="display:flex;justify-content:space-between;align-items:center;"><span>{cr}</span><span class="rt-badge" style="background:{bg}22;color:{bg};">{tg}</span></div></div>""", unsafe_allow_html=True)
            if i < len(corrs):
                st.markdown("<div style='text-align:center;color:#f0883e;font-size:0.75rem;padding:2px 0;font-weight:600;'>TRANSFER</div>", unsafe_allow_html=True)

def build_narrative(route, h):
    tb = route.get('time_breakdown',{})
    d = route.get('total_distance_km',0)
    ns = route.get('num_stops',0)
    nx = route.get('num_transfers',0)
    c = predict_crowding_level(h)
    p = period_label(h)
    sp = 15 if (7<=h<=9 or 17<=h<=19) else (28 if (22<=h or h<=2) else 25)
    tt = tb.get('travel_time',0)
    wt = tb.get('waiting_time',0)
    xt = tb.get('transfer_time',0)
    tot = tb.get('total',0)
    cn = " x 1.2 (lalu lintas padat)" if c == "Padat" else (" x 0.8 (lalu lintas ringan)" if c == "Sepi" else "")
    int_stops = max(0, ns - 2)
    return f"""<div class="rt-narrative"><strong>Cara Perhitungan Estimasi Ini</strong><br><br>Rute ini mencakup <strong>{d} km</strong> dengan <strong>{ns} halte</strong> ({nx} perubahan koridor). Estimasi <strong>{tot} menit</strong> adalah jumlah dari tiga komponen:<br><br>- <strong>Perjalanan ({tt} menit):</strong> {d} km / {sp} km/jam x 60{cn} = {tt} menit.<br>- <strong>Menunggu ({wt} menit):</strong> Waktu tunggu bus awal + {int_stops} halte antara @ 2 menit masing-masing.<br>- <strong>Transfer ({xt} menit):</strong> {nx} perubahan koridor @ 6 menit masing-masing.<br><br><strong>{h:02d}:00 - {p} - Kepadatan: {c}</strong></div>"""

# ==================== LOGIKA PENCARIAN ====================
if search_btn:
    if source == target:
        st.session_state.search_result = None
        st.session_state.selected_route_idx = None
        st.session_state.selected_route_data = None
        st.session_state.last_search = None
        st.error("Halte asal dan tujuan harus berbeda. Silakan pilih dua halte yang berbeda.")
    else:
        key = f"{source}-{target}-{selected_hour}"
        if key != st.session_state.last_search:
            st.session_state.selected_route_idx = None
            st.session_state.selected_route_data = None
            st.session_state.search_result = None
        st.session_state.last_search = key
        with st.spinner("Mencari rute terbaik..."):
            result = get_route_recommendations(source, target, selected_hour, num_routes=2)
        st.session_state.search_result = result
        if result['success'] and result['num_routes'] > 0:
            st.success(f"Rute Ditemukan: {source} → {target} pukul {selected_hour:02d}:00 ({period_label(selected_hour)})")

# ==================== KARTU RUTE (sebelum dipilih) ====================
if (st.session_state.search_result and st.session_state.search_result.get('success')
    and st.session_state.selected_route_idx is None):
    res = st.session_state.search_result
    st.markdown(f"<h4 style='font-weight:600;margin-top:0.5rem;'>Pilihan Rute ({res['num_routes']} tersedia)</h4>", unsafe_allow_html=True)
    cols = st.columns(min(res['num_routes'], 2))
    for ci, r in enumerate(res['routes']):
        with cols[ci % len(cols)]:
            corrs = r.get('corridors',[])
            cl = corrs[0] if corrs else "Langsung"
            if len(corrs) > 1:
                cl += f" (+{len(corrs)-1})"
            ns = r.get('num_stops','?')
            et = r.get('estimated_time','?')
            nx = r.get('num_transfers','?')
            d = r.get('total_distance_km')
            ds = f"{d} km" if d else "-"
            qual = r.get('estimation_quality','akurat')
            corr_s = " → ".join(corrs[:2])
            if len(corrs) > 2:
                corr_s += f" (+{len(corrs)-2})"
            
            with st.container(border=True):
                st.subheader(f":blue[{cl}]")
                if qual == 'kasar':
                    st.caption(":yellow[Perkiraan kasar - beberapa segmen menggunakan jarak default]")
                mc1, mc2, mc3, mc4 = st.columns(4)
                with mc1: st.metric("Durasi", f"{et} menit")
                with mc2: st.metric("Halte", ns)
                with mc3: st.metric("Jarak", ds)
                with mc4: st.metric("Transfer", nx)
                
                journey_html = format_journey_wrap(r.get('haltes',[]), max_per_line=4)
                st.markdown(f"""
                <div style="background:#0f172a; border-radius:8px; padding:6px 8px; margin:6px 0; font-size:0.6rem; line-height:1.5; color:#94a3b8; border-left:2px solid #38bdf8;">
                    <div style="font-weight:600; margin-bottom:3px;">Jalur Rute:</div>
                    {journey_html}
                </div>
                """, unsafe_allow_html=True)
                
                st.caption(f"Koridor: {corr_s}")
                if st.button("Pilih Rute", key=f"sel_{ci}", use_container_width=True, type="primary"):
                    st.session_state.selected_route_idx = ci
                    st.session_state.selected_route_data = res['routes'][ci]
                    st.rerun()

# ==================== DETAIL RUTE TERPILIH ====================
if st.session_state.selected_route_data is not None:
    if st.button("← Kembali ke daftar rute"):
        st.session_state.selected_route_idx = None
        st.session_state.selected_route_data = None
        st.rerun()
    rte = st.session_state.selected_route_data
    lb = (rte.get('corridors') or ['Langsung'])[0]
    draw_detail(rte, lb, selected_hour)
    st.markdown(build_narrative(rte, selected_hour), unsafe_allow_html=True)

# ==================== BAGIAN BAWAH (CUACA & LALU LINTAS) ====================
if st.session_state.search_result is not None:
    st.markdown("---")
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        st.markdown("<h5 style='font-size:0.75rem;color:#8b949e;text-transform:uppercase;margin-bottom:0.3rem;'>Cuaca</h5>", unsafe_allow_html=True)
        try:
            w = get_weather_data(selected_hour)
            wc1, wc2 = st.columns(2)
            with wc1: st.metric("Suhu", f"{w['temperature']}C")
            with wc2: st.metric("Kelembaban", f"{w['humidity']}%")
            st.caption(f"Kondisi: {w['condition']}")
        except:
            st.caption("Data cuaca tidak tersedia")
    with col_f2:
        st.markdown("<h5 style='font-size:0.75rem;color:#8b949e;text-transform:uppercase;margin-bottom:0.3rem;'>Analisis Lalu Lintas</h5>", unsafe_allow_html=True)
        try:
            dist_km = None
            if st.session_state.selected_route_data is not None:
                dist_km = st.session_state.selected_route_data.get('total_distance_km')
            elif st.session_state.search_result and st.session_state.search_result.get('success'):
                routes = st.session_state.search_result.get('routes', [])
                if routes:
                    dist_km = routes[0].get('total_distance_km')
            if dist_km:
                c = predict_crowding_level(selected_hour)
                t = predict_travel_time(dist_km, selected_hour, c)
                tc1, tc2 = st.columns(2)
                with tc1: st.metric("Kepadatan", c)
                with tc2: st.metric(f"Estimasi ({dist_km} km)", f"{t} menit")
            else:
                st.caption("Data rute tidak tersedia untuk analisis")
        except:
            st.caption("Analisis tidak tersedia")
else:
    st.info("✨ Selamat datang! Pilih halte asal dan tujuan di atas, lalu klik **Cari Rute** untuk mendapatkan rekomendasi rute.")
    st.markdown("<div style='color:#6e7681;font-size:0.8rem;padding:6px 0;'>Masukkan titik awal dan tujuan Anda, maka sistem akan menghitung rute Transjakarta optimal berdasarkan kondisi lalu lintas real-time dan konektivitas koridor.</div>", unsafe_allow_html=True)

# ==================== FOOTER ====================
st.markdown("<div class='footer'>Smart Transjakarta Route Optimizer | Didukung oleh Graph Routing dan Machine Learning | Proyek Data Science</div>", unsafe_allow_html=True)