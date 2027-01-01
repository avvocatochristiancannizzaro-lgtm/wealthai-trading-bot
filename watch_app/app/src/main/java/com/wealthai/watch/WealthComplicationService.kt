package com.wealthai.watch

import android.app.PendingIntent
import android.content.Intent
import androidx.wear.watchface.complications.data.ComplicationData
import androidx.wear.watchface.complications.data.ComplicationType
import androidx.wear.watchface.complications.data.PlainComplicationText
import androidx.wear.watchface.complications.data.ShortTextComplicationData
import androidx.wear.watchface.complications.datasource.ComplicationDataSourceService
import androidx.wear.watchface.complications.datasource.ComplicationRequest
import org.json.JSONObject
import java.net.URL
import java.util.Locale

class WealthComplicationService : ComplicationDataSourceService() {

    override fun getPreviewData(type: ComplicationType): ComplicationData? {
        if (type != ComplicationType.SHORT_TEXT) return null
        return ShortTextComplicationData.Builder(
            text = PlainComplicationText.Builder("€76.28").build(),
            contentDescription = PlainComplicationText.Builder("Patrimonio WealthAI").build()
        )
            .setTitle(PlainComplicationText.Builder("+0.0%").build())
            .build()
    }

    override fun onComplicationRequest(
        request: ComplicationRequest,
        listener: ComplicationRequestListener
    ) {
        if (request.complicationType != ComplicationType.SHORT_TEXT) {
            listener.onComplicationData(null)
            return
        }

        // Esegue la chiamata di rete in background per evitare NetworkOnMainThreadException
        Thread {
            val (totalStr, pnlStr) = fetchPublicPortfolio()

            val launchIntent = Intent(this, MainActivity::class.java)
            val pendingIntent = PendingIntent.getActivity(
                this,
                0,
                launchIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )

            val data = ShortTextComplicationData.Builder(
                text = PlainComplicationText.Builder(totalStr).build(),
                contentDescription = PlainComplicationText.Builder("WealthAI: $totalStr ($pnlStr)").build()
            )
                .setTitle(PlainComplicationText.Builder(pnlStr).build())
                .setTapAction(pendingIntent)
                .build()

            listener.onComplicationData(data)
        }.start()
    }

    private fun fetchPublicPortfolio(): Pair<String, String> {
        return try {
            val url =
                "https://raw.githubusercontent.com/avvocatochristiancannizzaro-lgtm/wealthai-trading-bot/main/portafoglio_pubblico.json"
            val root = JSONObject(URL(url).readText())
            val totalEur = root.optDouble("patrimonio_totale_eur", 0.0)
            val pnlPct = root.optDouble("pnl_pct", 0.0)

            val totalText = String.format(Locale.ITALY, "€%.2f", totalEur)
            val pnlText = String.format(Locale.ITALY, "%+.1f%%", pnlPct)
            totalText to pnlText
        } catch (_: Exception) {
            "Wealth" to "--"
        }
    }
}
