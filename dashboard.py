import json
import os
import streamlit as st
import plotly.graph_objects as go
import pandas as pd

import analista
import esecutore
import tesoriere
import config

FILE_STORICO_ORDINI = "storico_compravendite.json"
FILE_STORICO_PATRIMONIO = "storico_patrimonio.json"

st.set_page_config(
    page_title="WealthAI • Dashboard Kraken",
    page_icon="💎",
    layout="wide"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Nasconde barra superiore, toolbar e badge di Streamlit Cloud */
    #MainMenu,
    header,
    footer,
    [data-testid="stToolbar"],
    [data-testid="stDecoration"],
    [data-testid="stStatusWidget"],
    .viewerBadge_container__r5tak,
    .styles_viewerBadge__CvC9N {
        display: none !important;
    }

    .block-container {
        padding-top: 0.75rem !important;
        padding-bottom: 2.4rem !important;
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
        max-width: 100% !important;
    }

    .stApp {
        background: radial-gradient(circle at 20% 0%, #172554 0%, #0b1120 45%, #060911 100%);
        color: #f8fafc;
    }

    /* Header compatto stile app */
    .app-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 4px 2px 10px 2px;
    }
    .app-title {
        font-size: 1.38rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        color: #ffffff;
    }
    .app-badge {
        background: rgba(34, 197, 94, 0.16);
        border: 1px solid rgba(74, 222, 128, 0.35);
        color: #4ade80;
        font-size: 0.7rem;
        font-weight: 700;
        padding: 4px 10px;
        border-radius: 999px;
        letter-spacing: 0.04em;
    }

    /* Pulsanti moderni */
    .stButton > button,
    .stDownloadButton > button {
        background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%) !important;
        color: #ffffff !important;
        border: 1px solid rgba(147, 197, 253, 0.35) !important;
        border-radius: 14px !important;
        font-weight: 600 !important;
        padding: 0.58rem 1rem !important;
        width: 100%;
        box-shadow: 0 6px 18px rgba(37, 99, 235, 0.28);
        transition: all 0.2s ease;
    }
    .stDownloadButton > button {
        background: rgba(30, 41, 59, 0.9) !important;
        border: 1px solid rgba(148, 163, 184, 0.25) !important;
        box-shadow: none;
    }

    /* Card KPI stile Glassmorphism */
    .kpi-card,
    div[data-testid="stMetric"] {
        background: linear-gradient(145deg, rgba(30, 41, 59, 0.72), rgba(15, 23, 42, 0.92));
        border: 1px solid rgba(255, 255, 255, 0.09);
        border-radius: 18px;
        padding: 14px 16px;
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.32);
        backdrop-filter: blur(10px);
        margin-bottom: 10px;
    }
    .kpi-label,
    div[data-testid="stMetric"] label {
        color: #94a3b8 !important;
        font-size: 0.68rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        display: block;
    }
    .kpi-value,
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        font-size: 1.32rem !important;
        font-weight: 800 !important;
        letter-spacing: -0.02em;
        color: #ffffff !important;
        margin: 4px 0 2px 0;
    }
    .kpi-sub {
        font-size: 0.76rem;
        color: #38bdf8;
        font-weight: 500;
    }

    /* Card Crypto griglia 2x2 */
    .crypto-card {
        background: linear-gradient(160deg, rgba(22, 32, 52, 0.85), rgba(13, 20, 36, 0.95));
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 12px 13px;
        margin-bottom: 10px;
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.25);
    }
    .crypto-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 6px;
    }
    .crypto-name {
        font-weight: 700;
        font-size: 0.96rem;
        color: #f8fafc;
    }
    .crypto-price {
        font-size: 1.18rem;
        font-weight: 800;
        color: #ffffff;
        letter-spacing: -0.01em;
        margin-bottom: 2px;
    }
    .crypto-status {
        font-size: 0.7rem;
        color: #94a3b8;
    }
    .pill-up {
        background: rgba(34, 197, 94, 0.18);
        color: #4ade80;
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.72rem;
        font-weight: 700;
    }
    .pill-down {
        background: rgba(239, 68, 68, 0.18);
        color: #f87171;
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.72rem;
        font-weight: 700;
    }

    /* Tabs più puliti su mobile */
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background: rgba(15, 23, 42, 0.65);
        padding: 4px;
        border-radius: 14px;
        border: 1px solid rgba(255, 255, 255, 0.06);
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        padding: 6px 10px;
        font-size: 0.8rem;
        font-weight: 600;
        color: #94a3b8;
    }
    .stTabs [aria-selected="true"] {
        background: rgba(37, 99, 235, 0.25) !important;
        color: #38bdf8 !important;
    }

    [data-testid="stDataFrame"] > div {
        background: rgba(15, 23, 42, 0.92) !important;
        border: 1px solid rgba(148, 163, 184, 0.18) !important;
        border-radius: 14px !important;
    }
</style>
""", unsafe_allow_html=True)


def carica_json(percorso):
    if os.path.exists(percorso):
        try:
            with open(percorso, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []


st.markdown("""
<div class="app-header">
    <div class="app-title">💎 WealthAI</div>
    <div class="app-badge">● LIVE H24</div>
</div>
""", unsafe_allow_html=True)

if st.button("🔄 Aggiorna Dati Ora"):
    st.rerun()

# --- LETTURA SALDO REALE DA KRAKEN ---
eur_liquidi = 0.0
monete_possedute = []
errore_kraken = None

try:
    ex = esecutore.connetti_exchange()
    bilancio = ex.fetch_balance()
    eur_liquidi = float(bilancio.get("free", {}).get("EUR", 0.0) or 0.0)
    simboli_base = [s.split("/")[0] for s in getattr(config, "WATCHLIST_CRYPTO", config.CRYPTO_PRINCIPALI)]
    for k in simboli_base:
        tot = float(bilancio.get("total", {}).get(k, 0.0) or 0.0)
        if tot > 0.00001:
            monete_possedute.append({"Moneta": k, "Quantità": round(tot, 6)})
except Exception as e:
    errore_kraken = str(e)

if errore_kraken:
    st.warning(f"Nota lettura saldo Kraken: {errore_kraken}")

# --- PREZZI LIVE ---
simboli = getattr(config, "WATCHLIST_CRYPTO", config.CRYPTO_PRINCIPALI)
mappa_prezzi = {}
carte_crypto = []
valore_crypto_eur = 0.0

for sim in simboli:
    try:
        df_s = analista.scarica_dati(sim, config.TIMEFRAME)
        prezzo = float(df_s["close"].iloc[-1])
        prezzo_prec = float(df_s["close"].iloc[0])
        var_pct = ((prezzo - prezzo_prec) / prezzo_prec) * 100 if prezzo_prec else 0.0
        base = sim.split("/")[0]
        mappa_prezzi[base] = prezzo
        carte_crypto.append((base, prezzo, var_pct))
    except Exception:
        pass

for m in monete_possedute:
    p = mappa_prezzi.get(m["Moneta"], 0.0)
    m["Prezzo (€)"] = round(p, 4 if p < 10 else 2)
    m["Valore (€)"] = round(m["Quantità"] * p, 2)
    valore_crypto_eur += m["Valore (€)"]

patrimonio_totale = eur_liquidi + valore_crypto_eur
storico = carica_json(FILE_STORICO_ORDINI)
ultimo_controllo = storico[0].get("Data/Ora", "In attesa") if storico else "In attesa"

# --- KPI PRINCIPALI ---
k1, k2, k3 = st.columns(3)
with k1:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">Patrimonio Totale</div>
        <div class="kpi-value">€{patrimonio_totale:,.2f}</div>
        <div class="kpi-sub">EUR: €{eur_liquidi:,.2f} • Crypto: €{valore_crypto_eur:,.2f}</div>
    </div>
    """, unsafe_allow_html=True)
with k2:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">Asset Attivi</div>
        <div class="kpi-value">{len(monete_possedute)} Crypto</div>
        <div class="kpi-sub">{len(simboli)} coppie EUR monitorate</div>
    </div>
    """, unsafe_allow_html=True)
with k3:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">Ultimo Ciclo</div>
        <div class="kpi-value">{ultimo_controllo}</div>
        <div class="kpi-sub">Monitoraggio automatico H24</div>
    </div>
    """, unsafe_allow_html=True)

# --- GRIGLIA 2x2 CRIPTO ---
if carte_crypto:
    st.markdown("### 🏆 Mercati Monitorati")
    for i in range(0, len(carte_crypto), 2):
        cols = st.columns(2)
        for j, (nome, prezzo, var_pct) in enumerate(carte_crypto[i:i + 2]):
            pill_class = "pill-up" if var_pct >= 0 else "pill-down"
            segno = "+" if var_pct >= 0 else ""
            prezzo_fmt = f"€{prezzo:,.2f}" if prezzo >= 10 else f"€{prezzo:,.4f}"
            with cols[j]:
                st.markdown(f"""
                <div class="crypto-card">
                    <div class="crypto-header">
                        <span class="crypto-name">{nome}</span>
                        <span class="{pill_class}">{segno}{var_pct:.2f}%</span>
                    </div>
                    <div class="crypto-price">{prezzo_fmt}</div>
                    <div class="crypto-status">{nome}/EUR</div>
                </div>
                """, unsafe_allow_html=True)

st.write("")

# --- SCHEDE ---
tab_pnl, tab_pf, tab_graf, tab_log = st.tabs([
    "📊 P&L",
    "💼 Portafoglio",
    "📈 Grafici",
    "📜 Diario AI"
])

with tab_pnl:
    snap = carica_json(FILE_STORICO_PATRIMONIO)
    if not snap:
        st.info("In attesa del primo snapshot in `storico_patrimonio.json`.")
    else:
        df_p = pd.DataFrame(snap)
        df_p["dt"] = pd.to_datetime(df_p["timestamp"])
        ultimo = df_p.iloc[-1]

        p_tot = float(ultimo.get("patrimonio_totale", patrimonio_totale))
        p_pnl = float(ultimo.get("pnl_eur", 0.0))
        p_pct = float(ultimo.get("pnl_pct", 0.0))
        p_eur = float(ultimo.get("eur_liquidi", eur_liquidi))
        p_btc = float(ultimo.get("benchmark_btc_eur", 0.0))
        delta_bh = round(p_tot - p_btc, 2) if p_btc > 0 else 0.0

        c1, c2, c3 = st.columns(3)
        c1.metric("Patrimonio", f"€{p_tot:,.2f}", f"{p_pnl:+.2f} € ({p_pct:+.2f}%)")
        c2.metric("EUR Liquidi", f"€{p_eur:,.2f}")
        c3.metric("vs BTC", f"€{p_btc:,.2f}" if p_btc > 0 else "N/D", f"{delta_bh:+.2f} €" if p_btc > 0 else None)

        fig_pnl = go.Figure()
        fig_pnl.add_trace(go.Scatter(
            x=df_p["dt"],
            y=df_p["patrimonio_totale"],
            name="Bot (€)",
            mode="lines+markers",
            line=dict(color="#38bdf8", width=3, shape="spline")
        ))
        if "benchmark_btc_eur" in df_p.columns and df_p["benchmark_btc_eur"].max() > 0:
            fig_pnl.add_trace(go.Scatter(
                x=df_p["dt"],
                y=df_p["benchmark_btc_eur"],
                name="BTC (€)",
                mode="lines",
                line=dict(color="#f59e0b", width=2, dash="dash")
            ))
        fig_pnl.add_hline(
            y=tesoriere.CAPITALE_RIFERIMENTO_EUR,
            line_dash="dot",
            line_color="#94a3b8",
            annotation_text=f"Partenza: €{tesoriere.CAPITALE_RIFERIMENTO_EUR:.2f}",
            annotation_position="top left"
        )
        fig_pnl.update_layout(
            template="plotly_dark",
            height=300,
            margin=dict(l=0, r=0, t=20, b=0),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_pnl, use_container_width=True)

        csv_pnl = df_p.drop(columns=["dt"], errors="ignore").to_csv(
            index=False, sep=";", decimal=","
        ).encode("utf-8-sig")
        st.download_button(
            label="📥 Scarica dati grafico (Excel / CSV)",
            data=csv_pnl,
            file_name="andamento_portafoglio_wealthai.csv",
            mime="text/csv",
        )

with tab_pf:
    if monete_possedute:
        st.dataframe(pd.DataFrame(monete_possedute), use_container_width=True, hide_index=True)
    else:
        st.info("Nessuna criptovaluta rilevata in portafoglio.")

with tab_graf:
    scelta = st.selectbox("Seleziona criptovaluta:", simboli)
    df_g = analista.scarica_dati(scelta, config.TIMEFRAME)
    df_g["Ora"] = pd.to_datetime(df_g["timestamp"], unit="ms")
    colore_linea = "#22c55e" if df_g["close"].iloc[-1] >= df_g["close"].iloc[0] else "#ef4444"
    colore_area = "rgba(34, 197, 94, 0.14)" if colore_linea == "#22c55e" else "rgba(239, 68, 68, 0.14)"

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df_g["Ora"], y=df_g["close"], mode="lines",
        line=dict(color=colore_linea, width=3, shape="spline"),
        fill="tozeroy", fillcolor=colore_area
    ))
    fig.update_layout(
        template="plotly_dark", height=320, margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)"
    )
    st.plotly_chart(fig, use_container_width=True)

    csv_graf = df_g[["Ora", "open", "high", "low", "close", "volume"]].to_csv(
        index=False, sep=";", decimal=","
    ).encode("utf-8-sig")
    st.download_button(
        label=f"📥 Scarica storico {scelta} (Excel / CSV)",
        data=csv_graf,
        file_name=f"storico_{scelta.replace('/', '_')}.csv",
        mime="text/csv",
    )

with tab_log:
    if storico:
        st.dataframe(pd.DataFrame(storico), use_container_width=True, hide_index=True)
    else:
        st.info("In attesa del primo ciclo registrato in storico_compravendite.json.")
