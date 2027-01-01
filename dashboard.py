import json
import os
import streamlit as st
import streamlit.components.v1 as components
import plotly.graph_objects as go
import pandas as pd

import analista
import esecutore
import tesoriere
import config

FILE_STORICO_ORDINI = "storico_compravendite.json"
FILE_STORICO_PATRIMONIO = "storico_patrimonio.json"
FILE_REPORT_AI = "report_analisi_ai.json"

st.set_page_config(
    page_title="WealthAI • Dashboard Kraken",
    page_icon="💎",
    layout="wide"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

/* Nasconde elementi Streamlit Cloud */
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
    padding-top: 0.65rem !important;
    padding-bottom: 2.5rem !important;
    padding-left: 0.75rem !important;
    padding-right: 0.75rem !important;
    max-width: 100% !important;
}

.stApp {
    background:
        radial-gradient(circle at 12% -5%, rgba(56, 189, 248, 0.16) 0%, transparent 42%),
        radial-gradient(circle at 88% 8%, rgba(168, 85, 247, 0.14) 0%, transparent 38%),
        linear-gradient(180deg, #070b14 0%, #05080f 100%);
    color: #f8fafc;
}

/* Top bar */
.top-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 4px 2px 10px 2px;
}
.brand-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.42rem;
    font-weight: 700;
    letter-spacing: -0.03em;
    background: linear-gradient(90deg, #ffffff 0%, #38bdf8 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.live-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(16, 185, 129, 0.14);
    border: 1px solid rgba(52, 211, 153, 0.4);
    color: #34d399;
    font-size: 0.68rem;
    font-weight: 700;
    padding: 5px 10px;
    border-radius: 999px;
    letter-spacing: 0.06em;
}
.live-dot {
    width: 7px;
    height: 7px;
    background: #34d399;
    border-radius: 50%;
    box-shadow: 0 0 8px #34d399;
}

/* Hero Card Patrimonio */
.hero-card {
    background: linear-gradient(145deg, rgba(15, 23, 42, 0.92) 0%, rgba(17, 24, 39, 0.98) 100%);
    border: 1px solid rgba(56, 189, 248, 0.30);
    border-radius: 24px;
    padding: 20px 18px 18px 18px;
    text-align: center;
    box-shadow:
        0 14px 36px rgba(0, 0, 0, 0.45),
        inset 0 1px 0 rgba(255, 255, 255, 0.08);
    margin-bottom: 12px;
}
.hero-label {
    font-size: 0.68rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: #94a3b8;
    margin-bottom: 6px;
}
.hero-value {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 2.35rem;
    font-weight: 700;
    letter-spacing: -0.03em;
    color: #ffffff;
    line-height: 1.05;
    margin-bottom: 8px;
}
.hero-pnl-up {
    display: inline-block;
    background: rgba(34, 197, 94, 0.16);
    border: 1px solid rgba(74, 222, 128, 0.35);
    color: #4ade80;
    font-size: 0.8rem;
    font-weight: 700;
    padding: 4px 12px;
    border-radius: 999px;
}
.hero-pnl-down {
    display: inline-block;
    background: rgba(239, 68, 68, 0.16);
    border: 1px solid rgba(248, 113, 113, 0.35);
    color: #f87171;
    font-size: 0.8rem;
    font-weight: 700;
    padding: 4px 12px;
    border-radius: 999px;
}
.hero-split {
    display: flex;
    justify-content: space-between;
    margin-top: 14px;
    padding-top: 12px;
    border-top: 1px solid rgba(255, 255, 255, 0.07);
    font-size: 0.78rem;
    color: #cbd5e1;
}
.hero-split b {
    color: #f8fafc;
    font-weight: 700;
}

/* Pulsanti */
.stButton > button {
    background: linear-gradient(135deg, #0ea5e9 0%, #2563eb 100%) !important;
    color: #ffffff !important;
    border: 1px solid rgba(125, 211, 252, 0.35) !important;
    border-radius: 14px !important;
    font-weight: 600 !important;
    font-size: 0.86rem !important;
    padding: 0.52rem 1rem !important;
    width: 100%;
    box-shadow: 0 6px 20px rgba(14, 165, 233, 0.28);
}
.stDownloadButton > button {
    background: rgba(15, 23, 42, 0.85) !important;
    color: #e2e8f0 !important;
    border: 1px solid rgba(148, 163, 184, 0.22) !important;
    border-radius: 12px !important;
    font-size: 0.8rem !important;
    font-weight: 600 !important;
    width: 100%;
}

/* Card Crypto 2x2 */
.crypto-card {
    background: linear-gradient(160deg, rgba(17, 24, 39, 0.88), rgba(10, 15, 26, 0.96));
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 18px;
    padding: 12px 13px;
    margin-bottom: 10px;
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.28);
}
.crypto-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 7px;
}
.crypto-sym {
    font-family: 'Space Grotesk', sans-serif;
    font-weight: 700;
    font-size: 0.98rem;
    color: #f8fafc;
}
.crypto-val {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.18rem;
    font-weight: 700;
    color: #ffffff;
    letter-spacing: -0.02em;
}
.crypto-pair {
    font-size: 0.68rem;
    color: #64748b;
    margin-top: 2px;
}
.pill-up {
    background: rgba(34, 197, 94, 0.16);
    color: #4ade80;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 0.7rem;
    font-weight: 700;
}
.pill-down {
    background: rgba(239, 68, 68, 0.16);
    color: #f87171;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 0.7rem;
    font-weight: 700;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 5px;
    background: rgba(15, 23, 42, 0.72);
    padding: 4px;
    border-radius: 14px;
    border: 1px solid rgba(255, 255, 255, 0.06);
}
.stTabs [data-baseweb="tab"] {
    border-radius: 10px;
    padding: 7px 9px;
    font-size: 0.78rem;
    font-weight: 600;
    color: #94a3b8;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, rgba(14, 165, 233, 0.25), rgba(37, 99, 235, 0.25)) !important;
    color: #38bdf8 !important;
    border: 1px solid rgba(56, 189, 248, 0.28);
}

/* Metriche */
div[data-testid="stMetric"] {
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 16px;
    padding: 12px 13px;
}
div[data-testid="stMetric"] label {
    color: #94a3b8 !important;
    font-size: 0.68rem !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.15rem !important;
    font-weight: 700 !important;
}

[data-testid="stDataFrame"] > div {
    background: rgba(15, 23, 42, 0.92) !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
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


def mostra_mini_rete_mobile():
    html_rete = """
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        body { margin: 0; padding: 0; background: transparent; font-family: -apple-system, sans-serif; }
        .wrap {
            background: rgba(15, 23, 42, 0.78);
            border: 1px solid rgba(56, 189, 248, 0.22);
            border-radius: 16px;
            padding: 8px 12px;
        }
        @keyframes pulse {
            0%, 100% { filter: drop-shadow(0 0 4px currentColor); opacity: 0.92; }
            50% { filter: drop-shadow(0 0 12px currentColor); opacity: 1; }
        }
        @keyframes flow {
            0% { stroke-dashoffset: 160; }
            100% { stroke-dashoffset: 0; }
        }
        .beam { stroke-dasharray: 38 122; animation: flow 1.8s linear infinite; }
        .node { animation: pulse 2.2s ease-in-out infinite; }
    </style>
    </head>
    <body>
        <div class="wrap">
            <svg viewBox="0 0 360 66" width="100%" height="62" xmlns="http://www.w3.org/2000/svg">
                <defs>
                    <linearGradient id="g1" x1="0%" y1="0%" x2="100%" y2="0%">
                        <stop offset="0%" stop-color="#38bdf8"/>
                        <stop offset="100%" stop-color="#34d399"/>
                    </linearGradient>
                    <linearGradient id="g2" x1="0%" y1="0%" x2="100%" y2="0%">
                        <stop offset="0%" stop-color="#34d399"/>
                        <stop offset="100%" stop-color="#a855f7"/>
                    </linearGradient>
                </defs>
                <line x1="62" y1="26" x2="178" y2="26" stroke="#1e293b" stroke-width="3"/>
                <line x1="182" y1="26" x2="298" y2="26" stroke="#1e293b" stroke-width="3"/>
                <line x1="62" y1="26" x2="178" y2="26" stroke="url(#g1)" stroke-width="3" stroke-linecap="round" class="beam"/>
                <line x1="182" y1="26" x2="298" y2="26" stroke="url(#g2)" stroke-width="3" stroke-linecap="round" class="beam"/>

                <g class="node" style="color:#38bdf8;">
                    <circle cx="48" cy="26" r="18" fill="#0f172a" stroke="#38bdf8" stroke-width="2.2"/>
                    <text x="48" y="31" text-anchor="middle" font-size="14">🧠</text>
                    <text x="48" y="57" text-anchor="middle" fill="#cbd5e1" font-size="9" font-weight="700">ANALISTA</text>
                </g>
                <g class="node" style="color:#34d399;">
                    <circle cx="180" cy="26" r="18" fill="#0f172a" stroke="#34d399" stroke-width="2.2"/>
                    <text x="180" y="31" text-anchor="middle" font-size="14">⚡</text>
                    <text x="180" y="57" text-anchor="middle" fill="#cbd5e1" font-size="9" font-weight="700">ESECUTORE</text>
                </g>
                <g class="node" style="color:#a855f7;">
                    <circle cx="312" cy="26" r="18" fill="#0f172a" stroke="#a855f7" stroke-width="2.2"/>
                    <text x="312" y="31" text-anchor="middle" font-size="14">🏦</text>
                    <text x="312" y="57" text-anchor="middle" fill="#cbd5e1" font-size="9" font-weight="700">TESORIERE</text>
                </g>
            </svg>
        </div>
    </body>
    </html>
    """
    components.html(html_rete, height=82)


# --- HEADER ---
st.markdown("""
<div class="top-bar">
    <div class="brand-title">💎 WealthAI</div>
    <div class="live-pill"><span class="live-dot"></span> LIVE H24</div>
</div>
""", unsafe_allow_html=True)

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

# P&L rispetto al capitale di riferimento
pnl_eur = patrimonio_totale - tesoriere.CAPITALE_RIFERIMENTO_EUR
pnl_pct = (pnl_eur / tesoriere.CAPITALE_RIFERIMENTO_EUR * 100) if tesoriere.CAPITALE_RIFERIMENTO_EUR > 0 else 0.0
pnl_cls = "hero-pnl-up" if pnl_eur >= 0 else "hero-pnl-down"

# --- HERO CARD PATRIMONIO ---
st.markdown(f"""
<div class="hero-card">
    <div class="hero-label">Patrimonio Totale Kraken</div>
    <div class="hero-value">€{patrimonio_totale:,.2f}</div>
    <div class="{pnl_cls}">{pnl_eur:+.2f} € ({pnl_pct:+.2f}%)</div>
    <div class="hero-split">
        <span>EUR liberi: <b>€{eur_liquidi:,.2f}</b></span>
        <span>Crypto: <b>€{valore_crypto_eur:,.2f}</b></span>
        <span>Ciclo: <b>{ultimo_controllo.split(' ')[-1] if ' ' in ultimo_controllo else ultimo_controllo}</b></span>
    </div>
</div>
""", unsafe_allow_html=True)

mostra_mini_rete_mobile()

if st.button("🔄 Aggiorna Dati"):
    st.rerun()

st.write("")

# --- SCHEDE ---
tab_pnl, tab_mercati, tab_pf, tab_log = st.tabs([
    "📊 P&L",
    "🌐 Mercati",
    "💼 Wallet",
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
        p_btc = float(ultimo.get("benchmark_btc_eur", 0.0))
        delta_bh = round(p_tot - p_btc, 2) if p_btc > 0 else 0.0

        c1, c2 = st.columns(2)
        c1.metric("Patrimonio", f"€{p_tot:,.2f}", f"{p_pnl:+.2f} € ({p_pct:+.2f}%)")
        c2.metric("vs Hold BTC", f"€{p_btc:,.2f}" if p_btc > 0 else "N/D", f"{delta_bh:+.2f} €" if p_btc > 0 else None)

        # Range Y pulito con margine (evita linee schiacciate)
        valori_y = list(df_p["patrimonio_totale"].astype(float))
        if "benchmark_btc_eur" in df_p.columns and df_p["benchmark_btc_eur"].max() > 0:
            valori_y += list(df_p["benchmark_btc_eur"].astype(float))
        valori_y.append(float(tesoriere.CAPITALE_RIFERIMENTO_EUR))
        y_min, y_max = min(valori_y), max(valori_y)
        pad = max((y_max - y_min) * 0.18, 0.8)

        fig_pnl = go.Figure()
        fig_pnl.add_trace(go.Scatter(
            x=df_p["dt"],
            y=df_p["patrimonio_totale"],
            name="Bot (€)",
            mode="lines",
            line=dict(color="#38bdf8", width=3, shape="spline"),
            fill="none",
            hovertemplate="<b>€%{y:,.2f}</b><br>%{x|%d/%m %H:%M}<extra>Bot</extra>"
        ))
        if "benchmark_btc_eur" in df_p.columns and df_p["benchmark_btc_eur"].max() > 0:
            fig_pnl.add_trace(go.Scatter(
                x=df_p["dt"],
                y=df_p["benchmark_btc_eur"],
                name="BTC (€)",
                mode="lines",
                line=dict(color="#fbbf24", width=2, dash="dot"),
                hovertemplate="<b>€%{y:,.2f}</b><br>%{x|%d/%m %H:%M}<extra>BTC</extra>"
            ))
        fig_pnl.add_hline(
            y=tesoriere.CAPITALE_RIFERIMENTO_EUR,
            line_dash="dash",
            line_color="rgba(148, 163, 184, 0.45)",
            annotation_text=f"Start €{tesoriere.CAPITALE_RIFERIMENTO_EUR:.2f}",
            annotation_font_color="#94a3b8",
            annotation_position="top left"
        )
        fig_pnl.update_layout(
            template="plotly_dark",
            height=290,
            margin=dict(l=0, r=6, t=26, b=0),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(showgrid=False, tickfont=dict(size=10, color="#64748b")),
            yaxis=dict(
                range=[y_min - pad, y_max + pad],
                side="right",
                showgrid=True,
                gridcolor="rgba(255,255,255,0.05)",
                tickprefix="€",
                tickfont=dict(size=10, color="#94a3b8")
            ),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=11))
        )
        st.plotly_chart(fig_pnl, use_container_width=True)

        csv_pnl = df_p.drop(columns=["dt"], errors="ignore").to_csv(
            index=False, sep=";", decimal=","
        ).encode("utf-8-sig")
        st.download_button(
            label="📥 Scarica andamento (Excel / CSV)",
            data=csv_pnl,
            file_name="andamento_portafoglio_wealthai.csv",
            mime="text/csv",
        )

with tab_mercati:
    if carte_crypto:
        for i in range(0, len(carte_crypto), 2):
            cols = st.columns(2)
            for j, (nome, prezzo, var_pct) in enumerate(carte_crypto[i:i + 2]):
                pill_class = "pill-up" if var_pct >= 0 else "pill-down"
                segno = "+" if var_pct >= 0 else ""
                prezzo_fmt = f"€{prezzo:,.2f}" if prezzo >= 10 else f"€{prezzo:,.4f}"
                with cols[j]:
                    st.markdown(f"""
                    <div class="crypto-card">
                        <div class="crypto-top">
                            <span class="crypto-sym">{nome}</span>
                            <span class="{pill_class}">{segno}{var_pct:.2f}%</span>
                        </div>
                        <div class="crypto-val">{prezzo_fmt}</div>
                        <div class="crypto-pair">{nome}/EUR</div>
                    </div>
                    """, unsafe_allow_html=True)

    scelta = st.selectbox("Grafico rapido:", simboli, format_func=lambda x: x.replace("/EUR", " / EUR"))
    df_g = analista.scarica_dati(scelta, config.TIMEFRAME)
    df_g["Ora"] = pd.to_datetime(df_g["timestamp"], unit="ms")
    is_up = df_g["close"].iloc[-1] >= df_g["close"].iloc[0]
    colore_linea = "#34d399" if is_up else "#f87171"

    p_min, p_max = float(df_g["close"].min()), float(df_g["close"].max())
    p_pad = max((p_max - p_min) * 0.15, p_min * 0.002)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df_g["Ora"],
        y=df_g["close"],
        mode="lines",
        line=dict(color=colore_linea, width=2.8, shape="spline"),
        hovertemplate="<b>€%{y:,.4f}</b><br>%{x|%d/%m %H:%M}<extra></extra>"
    ))
    fig.update_layout(
        template="plotly_dark",
        height=260,
        margin=dict(l=0, r=6, t=10, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=False, tickfont=dict(size=10, color="#64748b")),
        yaxis=dict(
            range=[p_min - p_pad, p_max + p_pad],
            side="right",
            showgrid=True,
            gridcolor="rgba(255,255,255,0.05)",
            tickfont=dict(size=10, color="#94a3b8")
        ),
        showlegend=False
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

with tab_pf:
    if monete_possedute:
        st.dataframe(pd.DataFrame(monete_possedute), use_container_width=True, hide_index=True)
    else:
        st.info("Nessuna criptovaluta rilevata in portafoglio.")

with tab_log:
    if os.path.exists(FILE_REPORT_AI):
        rep = carica_json(FILE_REPORT_AI)
        if isinstance(rep, dict) and rep.get("testo_analisi"):
            st.markdown(f"### 🧠 Ultima Analisi Automatica ({rep.get('data', '')})")
            st.info(rep["testo_analisi"])
            st.divider()

    if storico:
        st.dataframe(pd.DataFrame(storico), use_container_width=True, hide_index=True)
    else:
        st.info("In attesa del primo ciclo registrato in storico_compravendite.json.")
