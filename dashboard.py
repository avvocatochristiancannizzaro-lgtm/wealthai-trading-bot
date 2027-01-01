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
        padding-top: 0.9rem !important;
        padding-bottom: 2.2rem !important;
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
        max-width: 100% !important;
    }

    .stApp {
        background: radial-gradient(circle at top, #131c31 0%, #090d16 62%);
        color: #f8fafc;
    }

    h1 {
        font-size: 1.55rem !important;
        line-height: 1.15 !important;
        margin-bottom: 0.35rem !important;
    }

    .stButton > button {
        background: linear-gradient(135deg, #2563eb, #1d4ed8) !important;
        color: #ffffff !important;
        border: 1px solid rgba(147, 197, 253, 0.35) !important;
        border-radius: 12px !important;
        font-weight: 600 !important;
        padding: 0.55rem 1rem !important;
        width: 100%;
    }

    .kpi-card,
    div[data-testid="stMetric"] {
        background: rgba(15, 23, 42, 0.88);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 14px;
        padding: 12px 14px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.28);
        margin-bottom: 10px;
    }
    .kpi-label,
    div[data-testid="stMetric"] label {
        color: #94a3b8 !important;
        font-size: 0.72rem !important;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        display: block;
    }
    .kpi-value,
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        font-size: 1.2rem !important;
        font-weight: 700 !important;
        color: #f8fafc !important;
        margin: 4px 0;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #38bdf8;
    }

    .crypto-card {
        background: rgba(15, 23, 42, 0.9);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 14px;
        padding: 12px 13px;
        margin-bottom: 10px;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.25);
    }
    .crypto-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 4px;
    }
    .crypto-name {
        font-weight: 700;
        font-size: 0.98rem;
        color: #f8fafc;
    }
    .crypto-price {
        font-size: 1.18rem;
        font-weight: 700;
        color: #ffffff;
        margin-bottom: 3px;
    }
    .crypto-status {
        font-size: 0.74rem;
        color: #cbd5e1;
        line-height: 1.25;
    }
    .pill-up {
        background: rgba(34, 197, 94, 0.18);
        color: #4ade80;
        padding: 2px 7px;
        border-radius: 999px;
        font-size: 0.72rem;
        font-weight: 600;
    }
    .pill-down {
        background: rgba(239, 68, 68, 0.18);
        color: #f87171;
        padding: 2px 7px;
        border-radius: 999px;
        font-size: 0.72rem;
        font-weight: 600;
    }

    [data-testid="stDataFrame"] > div {
        background: rgba(15, 23, 42, 0.92) !important;
        border: 1px solid rgba(148, 163, 184, 0.2) !important;
        border-radius: 12px !important;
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


st.title("💎 WealthAI • Monitor Cloud Kraken")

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

# --- PREZZI LIVE (GRIGLIA 2x2) ---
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

if carte_crypto:
    st.markdown("### 🏆 Criptovalute Monitorate (EUR)")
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
                    <div class="crypto-status">Coppia {nome}/EUR</div>
                </div>
                """, unsafe_allow_html=True)

for m in monete_possedute:
    p = mappa_prezzi.get(m["Moneta"], 0.0)
    m["Prezzo (€)"] = round(p, 2)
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
        <div class="kpi-label">Patrimonio Totale Kraken</div>
        <div class="kpi-value">€{patrimonio_totale:,.2f}</div>
        <div class="kpi-sub">EUR liquidi: €{eur_liquidi:,.2f} • Crypto: €{valore_crypto_eur:,.2f}</div>
    </div>
    """, unsafe_allow_html=True)
with k2:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">Asset in Portafoglio</div>
        <div class="kpi-value">{len(monete_possedute)} Crypto</div>
        <div class="kpi-sub">Monitoraggio su {len(simboli)} coppie EUR</div>
    </div>
    """, unsafe_allow_html=True)
with k3:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">Ultimo Ciclo Cloud</div>
        <div class="kpi-value">{ultimo_controllo}</div>
        <div class="kpi-sub">Monitoraggio automatico H24</div>
    </div>
    """, unsafe_allow_html=True)

st.write("")

# --- SCHEDE ---
tab_pnl, tab_pf, tab_graf, tab_log = st.tabs([
    "📊 P&L Reale",
    "💼 Portafoglio",
    "📈 Grafici Live",
    "📜 Diario Decisioni AI"
])

with tab_pnl:
    st.markdown("### 📊 Rendimento Netto vs Buy & Hold BTC")
    snap = carica_json(FILE_STORICO_PATRIMONIO)

    if not snap:
        st.info("In attesa del primo snapshot in `storico_patrimonio.json` (verrà creato automaticamente al prossimo ciclo di GitHub Actions).")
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
        c1.metric("Patrimonio Totale", f"€{p_tot:,.2f}", f"{p_pnl:+.2f} € ({p_pct:+.2f}%)")
        c2.metric("EUR Liquidi", f"€{p_eur:,.2f}")
        c3.metric("vs Buy & Hold BTC", f"€{p_btc:,.2f}" if p_btc > 0 else "N/D", f"{delta_bh:+.2f} €" if p_btc > 0 else None)

        fig_pnl = go.Figure()
        fig_pnl.add_trace(go.Scatter(
            x=df_p["dt"],
            y=df_p["patrimonio_totale"],
            name="Bot (Totale €)",
            mode="lines+markers",
            line=dict(color="#38bdf8", width=3, shape="spline")
        ))
        if "benchmark_btc_eur" in df_p.columns and df_p["benchmark_btc_eur"].max() > 0:
            fig_pnl.add_trace(go.Scatter(
                x=df_p["dt"],
                y=df_p["benchmark_btc_eur"],
                name="Benchmark BTC (€)",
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
            height=320,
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

        st.caption(f"Riferimento capitale iniziale: €{tesoriere.CAPITALE_RIFERIMENTO_EUR:.2f} • Confronto BTC su {tesoriere.BTC_BENCHMARK_QTY} BTC.")

with tab_pf:
    if monete_possedute:
        st.dataframe(pd.DataFrame(monete_possedute), use_container_width=True, hide_index=True)
    else:
        st.info("Nessuna criptovaluta rilevata in portafoglio (o saldo interamente in EUR liquidi).")

with tab_graf:
    scelta = st.selectbox("Seleziona criptovaluta:", simboli)
    df_g = analista.scarica_dati(scelta, config.TIMEFRAME)
    df_g["Ora"] = pd.to_datetime(df_g["timestamp"], unit="ms")
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df_g["Ora"], y=df_g["close"], mode="lines",
        line=dict(color="#38bdf8", width=3, shape="spline"),
        fill="tozeroy", fillcolor="rgba(56, 189, 248, 0.14)"
    ))
    fig.update_layout(
        template="plotly_dark", height=340, margin=dict(l=0, r=0, t=10, b=0),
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
