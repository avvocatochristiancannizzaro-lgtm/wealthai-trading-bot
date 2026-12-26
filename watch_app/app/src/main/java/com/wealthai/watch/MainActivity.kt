package com.wealthai.watch

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.wear.compose.foundation.lazy.ScalingLazyColumn
import androidx.wear.compose.foundation.lazy.items
import androidx.wear.compose.foundation.lazy.rememberScalingLazyListState
import androidx.wear.compose.material.Button
import androidx.wear.compose.material.ButtonDefaults
import androidx.wear.compose.material.MaterialTheme
import androidx.wear.compose.material.Text
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.URL
import java.util.Locale

data class WatchTicker(
    val symbol: String,
    val priceEur: Double,
    val changePct: Double
)

data class HoldingItem(
    val asset: String,
    val amount: Double,
    val valueEur: Double
)

data class WatchSnapshot(
    val tickers: List<WatchTicker> = emptyList(),
    val holdings: List<HoldingItem> = emptyList(),
    val eurFree: Double = 0.0,
    val totalEur: Double = 0.0,
    val pnlEur: Double = 0.0,
    val pnlPct: Double = 0.0,
    val benchmarkBtcEur: Double = 0.0,
    val lastCycle: String = "In attesa",
    val lastAction: String = "Standby",
    val loading: Boolean = true,
    val error: String? = null
)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            WealthAiWatchApp()
        }
    }
}

@Composable
private fun WealthAiWatchApp() {
    val scope = rememberCoroutineScope()
    val listState = rememberScalingLazyListState()
    var state by remember { mutableStateOf(WatchSnapshot()) }

    fun refresh() {
        scope.launch {
            state = state.copy(loading = true, error = null)
            state = loadWatchSnapshot()
        }
    }

    LaunchedEffect(Unit) {
        refresh()
    }

    val bg = Color(0xFF090D16)
    val cardBg = Color(0xFF0F172A)
    val border = Color(0x3394A3B8)
    val accent = Color(0xFF2563EB)

    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(bg)
    ) {
        ScalingLazyColumn(
            state = listState,
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(horizontal = 10.dp, vertical = 24.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            item {
                val pnlColor = if (state.pnlEur >= 0.0) Color(0xFF4ADE80) else Color(0xFFF87171)
                Text(
                    text = "WealthAI",
                    color = Color(0xFF38BDF8),
                    fontSize = 15.sp,
                    fontWeight = FontWeight.Bold,
                    textAlign = TextAlign.Center
                )
                Text(
                    text = "Totale: ${String.format(Locale.ITALY, "€%.2f", state.totalEur)}",
                    color = Color.White,
                    fontSize = 14.sp,
                    fontWeight = FontWeight.Bold,
                    textAlign = TextAlign.Center
                )
                Text(
                    text = "P&L: ${String.format(Locale.ITALY, "%+.2f€ (%+.1f%%)", state.pnlEur, state.pnlPct)}",
                    color = pnlColor,
                    fontSize = 11.sp,
                    fontWeight = FontWeight.SemiBold,
                    textAlign = TextAlign.Center
                )
                Text(
                    text = "EUR liberi: ${String.format(Locale.ITALY, "€%.2f", state.eurFree)}",
                    color = Color(0xFF94A3B8),
                    fontSize = 10.sp,
                    textAlign = TextAlign.Center
                )
                if (state.benchmarkBtcEur > 0.0) {
                    Text(
                        text = "BTC hold: ${String.format(Locale.ITALY, "€%.2f", state.benchmarkBtcEur)}",
                        color = Color(0xFFF59E0B),
                        fontSize = 10.sp,
                        textAlign = TextAlign.Center
                    )
                }
                Text(
                    text = "Ciclo: ${state.lastCycle} • ${state.lastAction}",
                    color = Color(0xFFCBD5E1),
                    fontSize = 10.sp,
                    textAlign = TextAlign.Center
                )
            }

            if (state.loading && state.tickers.isEmpty()) {
                item {
                    Text(
                        text = "Caricamento...",
                        color = Color(0xFFCBD5E1),
                        fontSize = 12.sp
                    )
                }
            }

            state.error?.let { err ->
                item {
                    Text(
                        text = err,
                        color = Color(0xFFF87171),
                        fontSize = 11.sp,
                        textAlign = TextAlign.Center
                    )
                }
            }

            val rows = state.tickers.chunked(2)
            items(rows) { pair ->
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    pair.forEach { ticker ->
                        val isUp = ticker.changePct >= 0.0
                        val changeColor = if (isUp) Color(0xFF4ADE80) else Color(0xFFF87171)
                        val priceStr = if (ticker.priceEur >= 10.0) {
                            String.format(Locale.ITALY, "€%.2f", ticker.priceEur)
                        } else {
                            String.format(Locale.ITALY, "€%.4f", ticker.priceEur)
                        }

                        Column(
                            modifier = Modifier
                                .weight(1f)
                                .background(cardBg, RoundedCornerShape(12.dp))
                                .border(1.dp, border, RoundedCornerShape(12.dp))
                                .padding(8.dp)
                        ) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceBetween
                            ) {
                                Text(
                                    text = ticker.symbol,
                                    color = Color.White,
                                    fontSize = 11.sp,
                                    fontWeight = FontWeight.Bold
                                )
                                Text(
                                    text = String.format(Locale.ITALY, "%+.1f%%", ticker.changePct),
                                    color = changeColor,
                                    fontSize = 10.sp,
                                    fontWeight = FontWeight.SemiBold
                                )
                            }
                            Spacer(modifier = Modifier.height(2.dp))
                            Text(
                                text = priceStr,
                                color = Color(0xFFF8FAFC),
                                fontSize = 12.sp,
                                fontWeight = FontWeight.Bold
                            )
                        }
                    }
                }
            }

            item {
                Text(
                    text = "Portafoglio",
                    color = Color(0xFF38BDF8),
                    fontSize = 12.sp,
                    fontWeight = FontWeight.Bold
                )
            }

            if (state.holdings.isEmpty()) {
                item {
                    Text(
                        text = "Nessun asset in portafoglio",
                        color = Color(0xFF94A3B8),
                        fontSize = 10.sp,
                        textAlign = TextAlign.Center
                    )
                }
            } else {
                items(state.holdings) { item ->
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .background(cardBg, RoundedCornerShape(10.dp))
                            .border(1.dp, border, RoundedCornerShape(10.dp))
                            .padding(horizontal = 10.dp, vertical = 6.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Column {
                            Text(
                                text = item.asset,
                                color = Color.White,
                                fontSize = 11.sp,
                                fontWeight = FontWeight.Bold
                            )
                            Text(
                                text = String.format(Locale.ITALY, "%.6f", item.amount),
                                color = Color(0xFF94A3B8),
                                fontSize = 10.sp
                            )
                        }
                        Text(
                            text = String.format(Locale.ITALY, "€%.2f", item.valueEur),
                            color = Color(0xFF4ADE80),
                            fontSize = 11.sp,
                            fontWeight = FontWeight.SemiBold
                        )
                    }
                }
            }

            item {
                Button(
                    onClick = { refresh() },
                    colors = ButtonDefaults.buttonColors(backgroundColor = accent),
                    modifier = Modifier
                        .fillMaxWidth(0.75f)
                        .height(34.dp)
                ) {
                    Text(
                        text = if (state.loading) "..." else "Aggiorna",
                        style = MaterialTheme.typography.caption2,
                        color = Color.White
                    )
                }
            }
        }
    }
}

private suspend fun loadWatchSnapshot(): WatchSnapshot = withContext(Dispatchers.IO) {
    val pairs = listOf(
        "BTC" to "XXBTZEUR",
        "ETH" to "XETHZEUR",
        "SOL" to "SOLEUR",
        "XRP" to "XXRPZEUR"
    )
    val tickers = mutableListOf<WatchTicker>()
    val priceMap = mutableMapOf<String, Double>()
    var errorMsg: String? = null

    try {
        val url = "https://api.kraken.com/0/public/Ticker?pair=BTCEUR,ETHEUR,SOLEUR,XRPEUR"
        val jsonText = URL(url).readText()
        val root = JSONObject(jsonText)
        val result = root.optJSONObject("result")

        if (result != null) {
            for ((label, krakenKey) in pairs) {
                val altKey = when (label) {
                    "BTC" -> "BTCEUR"
                    "ETH" -> "ETHEUR"
                    "XRP" -> "XRPEUR"
                    else -> "SOLEUR"
                }
                val obj = result.optJSONObject(krakenKey) ?: result.optJSONObject(altKey)
                if (obj != null) {
                    val last = obj.optJSONArray("c")?.optString(0)?.toDoubleOrNull() ?: 0.0
                    val open = obj.optJSONArray("o")?.optString(0)?.toDoubleOrNull() ?: last
                    val pct = if (open > 0.0) ((last - open) / open) * 100.0 else 0.0
                    tickers.add(WatchTicker(label, last, pct))
                    priceMap[label] = last
                }
            }
        }
    } catch (_: Exception) {
        errorMsg = "Errore prezzi Kraken"
    }

    var lastCycle = "In attesa"
    var lastAction = "Standby"
    try {
        val rawUrl =
            "https://raw.githubusercontent.com/avvocatochristiancannizzaro-lgtm/wealthai-trading-bot/main/storico_compravendite.json"
        val arr = JSONArray(URL(rawUrl).readText())
        if (arr.length() > 0) {
            val first = arr.optJSONObject(0)
            lastCycle = first?.optString("Data/Ora", "In attesa") ?: "In attesa"
            lastAction = first?.optString("Azione", "Standby") ?: "Standby"
        }
    } catch (_: Exception) {
        // Mantiene i valori di default se lo storico non è ancora leggibile
    }

    var eurFree = 0.0
    var totalEur = 0.0
    var pnlEur = 0.0
    var pnlPct = 0.0
    var benchmarkBtcEur = 0.0
    val holdings = mutableListOf<HoldingItem>()
    try {
        val portfolioUrl =
            "https://raw.githubusercontent.com/avvocatochristiancannizzaro-lgtm/wealthai-trading-bot/main/portafoglio_pubblico.json"
        val pRoot = JSONObject(URL(portfolioUrl).readText())
        eurFree = pRoot.optDouble("eur_liberi", 0.0)
        totalEur = pRoot.optDouble("patrimonio_totale_eur", 0.0)
        pnlEur = pRoot.optDouble("pnl_eur", 0.0)
        pnlPct = pRoot.optDouble("pnl_pct", 0.0)
        benchmarkBtcEur = pRoot.optDouble("benchmark_btc_eur", 0.0)
        val arr = pRoot.optJSONArray("assets") ?: JSONArray()
        for (i in 0 until arr.length()) {
            val obj = arr.optJSONObject(i) ?: continue
            val asset = obj.optString("asset", "")
            val amount = obj.optDouble("quantita", 0.0)
            val fallbackPrice = priceMap[asset] ?: 0.0
            val valueEur = obj.optDouble("valore_eur", amount * fallbackPrice)
            if (asset.isNotBlank() && amount > 0.0) {
                holdings.add(HoldingItem(asset, amount, valueEur))
            }
        }
        if (totalEur == 0.0) {
            totalEur = eurFree + holdings.sumOf { it.valueEur }
        }
    } catch (_: Exception) {
        // Resta a 0 finché il JSON non è leggibile
    }

    WatchSnapshot(
        tickers = tickers,
        holdings = holdings,
        eurFree = eurFree,
        totalEur = totalEur,
        pnlEur = pnlEur,
        pnlPct = pnlPct,
        benchmarkBtcEur = benchmarkBtcEur,
        lastCycle = lastCycle,
        lastAction = lastAction,
        loading = false,
        error = errorMsg
    )
}
