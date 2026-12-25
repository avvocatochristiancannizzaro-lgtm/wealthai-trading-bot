import json
import os
from datetime import datetime
import streamlit as st
import plotly.graph_objects as go
import pandas as pd

import analista
import esecutore
import config

FILE_STORICO_ORDINI = "storico_compravendite.json"

st.set_page_config(
    page_title="WealthAI • Dashboard Kraken",
    page_icon="💎",
    layout="wide"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .stApp {
        background: radial-gradient(circle at 15% 10%, #131c31 0%, #090d16 55%, #06080f 100%);
        color: #f1f5f9;
    }
    .kpi-card {
        background: linear-gradient(145deg, rgba(30, 41, 59, 0.65), rgba(15, 23, 42, 0.85));
        border: 1px solid rgba(255, 255, 255, 0.09);
        border-radius: 16px;
        padding: 18px 20px;
    }
    .kpi-label { font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; color: #94a3b8; font-weight: 600; }
    .kpi-value { font-size: 1.65rem; font-weight: 700; color: #ffffff; margin: 4px 0; }
    .kpi-sub { font-size: 0.82rem; color: #38bdf8; }
    .crypto-card {
        background: rgba(22, 30, 46, 0.75);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 16px;
        margin-bottom: 12px;
    }
</style>
""", unsafe_allow_html=True)

def carica_storico():
    if os.path.exists(FILE_STORICO_ORDINI):
        try:
            with open(FILE_STORICO_ORDINI, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

st.title("💎 WealthAI • Monitor Cloud Kraken")
st.caption("Il bot gira automaticamente su GitHub Actions ogni 15 minuti (a PC spento).")

# Bottone di aggiornamento rapido
if st.button("🔄 Aggiorna Dati Ora"):
    st.rerun()

# --- LETTURA SALDO REALE DA KRAKEN ---
eur_liquidi = 0.0
monete_possedute = []
errore_kraken = None

try:
    ex = esecutore.connetti_exchange()
    bilancio = ex.fetch_balance()
    eur_liquidi = float(bilancio.get('free', {}).get('EUR', 0.0) or 0.0)
    simboli_base = [s.split("/")[0] for s in getattr(config, "WATCHLIST_CRYPTO", config.CRYPTO_PRINCIPALI)]
    for k in simboli_base:
        tot = float(bilancio.get('total', {}).get(k, 0.0) or 0.0)
        if tot > 0.00001:
            monete_possedute.append({"Moneta": k, "Quantità": round(tot, 6)})
except Exception as e:
    errore_kraken = str(e)

if errore_kraken:
    st.warning(f"Nota lettura saldo Kraken: {errore_kraken}")

# --- PREZZI LIVE ---
simboli = getattr(config, "WATCHLIST_CRYPTO", config.CRYPTO_PRINCIPALI)
mappa_prezzi = {}
valore_crypto_eur = 0.0

cols = st.columns(len(simboli))
for i, sim in enumerate(simboli):
    try:
        df_s = analista.scarica_dati(sim, config.TIMEFRAME)
        prezzo = float(df_s['close'].iloc[-1])
        prezzo_prec = float(df_s['close'].iloc[0])
        var_pct = ((prezzo - prezzo_prec) / prezzo_prec) * 100
        mappa_prezzi[sim.split("/")[0]] = prezzo
        colore = "#4ade80" if var_pct >= 0 else "#f87171"
        with cols[i]:
            st.markdown(f"""
            <div class="crypto-card">
                <div style="display:flex; justify-content:space-between;">
                    <b>{sim.replace('/EUR', '')}</b>
                    <span style="color:{colore}; font-weight:600;">{var_pct:+.2f}%</span>
                </div>
                <div style="font-size:1.35rem; font-weight:700; margin-top:6px;">€{prezzo:,.2f}</div>
            </div>
            """, unsafe_allow_html=True)
    except Exception:
        pass

for m in monete_possedute:
    p = mappa_prezzi.get(m["Moneta"], 0.0)
    m["Prezzo (€)"] = round(p, 2)
    m["Valore (€)"] = round(m["Quantità"] * p, 2)
    valore_crypto_eur += m["Valore (€)"]

patrimonio_totale = eur_liquidi + valore_crypto_eur
storico = carica_storico()
ultimo_controllo = storico[0].get("Data/Ora", "In attesa") if storico else "In attesa"

# --- KPI ---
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
        <div class="kpi-sub">GitHub Actions ogni 15 min</div>
    </div>
    """, unsafe_allow_html=True)

st.write("")

# --- SCHEDE ---
tab_pf, tab_graf, tab_log = st.tabs(["💼 Portafoglio", "📈 Grafici Live", "📜 Diario Decisioni AI"])

with tab_pf:
    if monete_possedute:
        st.dataframe(pd.DataFrame(monete_possedute), use_container_width=True, hide_index=True)
    else:
        st.info("Nessuna criptovaluta rilevata in portafoglio (o saldo interamente in EUR liquidi).")

with tab_graf:
    scelta = st.selectbox("Seleziona criptovaluta:", simboli)
    df_g = analista.scarica_dati(scelta, config.TIMEFRAME)
    df_g['Ora'] = pd.to_datetime(df_g['timestamp'], unit='ms')
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df_g['Ora'], y=df_g['close'], mode='lines',
        line=dict(color='#38bdf8', width=3, shape='spline'),
        fill='tozeroy', fillcolor='rgba(56, 189, 248, 0.14)'
    ))
    fig.update_layout(
        template="plotly_dark", height=340, margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)"
    )
    st.plotly_chart(fig, use_container_width=True)

with tab_log:
    if storico:
        st.dataframe(pd.DataFrame(storico), use_container_width=True, hide_index=True)
    else:
        st.info("In attesa del primo ciclo registrato in storico_compravendite.json.")
