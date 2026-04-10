const express = require("express");
const app = express();
app.use(express.json());

const TELEGRAM_TOKEN = process.env.TELEGRAM_TOKEN;
const TELEGRAM_CHAT_ID = process.env.TELEGRAM_CHAT_ID;

const TELEGRAM_API = `https://api.telegram.org/bot${TELEGRAM_TOKEN}`;

// ─── Formata a mensagem do sinal ─────────────────────────────────────────────
function buildMessage(data) {
  const emoji = data.tipo?.toUpperCase() === "COMPRA" ? "🟢" : "🔴";
  const tipoLabel = data.tipo?.toUpperCase() === "COMPRA" ? "COMPRA 📈" : "VENDA 📉";

  const alvos = [data.alvo1, data.alvo2, data.alvo3]
    .filter(Boolean)
    .map((a, i) => `  TP${i + 1}: \`${a}\``)
    .join("\n");

  const agora = new Date().toLocaleString("pt-BR", {
    timeZone: "America/Sao_Paulo",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });

  return [
    `${emoji} *SINAL DE ${tipoLabel}*`,
    ``,
    `📊 *Ativo:* \`${data.ativo || "—"}\``,
    `⏱ *Timeframe:* \`${data.timeframe || "M5"}\``,
    ``,
    `🎯 *Entrada:* \`${data.entrada || "—"}\``,
    `🛑 *Stop:* \`${data.stop || "—"}\``,
    ``,
    `🏁 *Alvos:*`,
    alvos || `  TP1: \`${data.alvo1 || "—"}\``,
    ``,
    data.observacao ? `💬 *Obs:* ${data.observacao}\n` : "",
    `🕐 ${agora}`,
    ``,
    `━━━━━━━━━━━━━━━━━━━━━━`,
    `_Sinal gerado automaticamente via TradingView_`,
  ]
    .join("\n")
    .replace(/\n{3,}/g, "\n\n");
}

// ─── Envia mensagem de texto ao Telegram ─────────────────────────────────────
async function sendMessage(text) {
  const res = await fetch(`${TELEGRAM_API}/sendMessage`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      chat_id: TELEGRAM_CHAT_ID,
      text,
      parse_mode: "Markdown",
    }),
  });
  return res.json();
}

// ─── Envia foto com legenda ao Telegram ──────────────────────────────────────
async function sendPhoto(photoUrl, caption) {
  const res = await fetch(`${TELEGRAM_API}/sendPhoto`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      chat_id: TELEGRAM_CHAT_ID,
      photo: photoUrl,
      caption,
      parse_mode: "Markdown",
    }),
  });
  return res.json();
}

// ─── Rota principal do webhook ────────────────────────────────────────────────
app.post("/webhook", async (req, res) => {
  try {
    console.log("📨 Payload recebido:", JSON.stringify(req.body, null, 2));

    const data = req.body;
    const mensagem = buildMessage(data);

    let resultado;

    // Se vier print do gráfico, envia como foto com a mensagem na legenda
    if (data.chart_url) {
      resultado = await sendPhoto(data.chart_url, mensagem);
    } else {
      resultado = await sendMessage(mensagem);
    }

    console.log("✅ Telegram response:", JSON.stringify(resultado));
    res.json({ ok: true, telegram: resultado });
  } catch (err) {
    console.error("❌ Erro:", err.message);
    res.status(500).json({ ok: false, error: err.message });
  }
});

// ─── Health check ─────────────────────────────────────────────────────────────
app.get("/", (req, res) => {
  res.json({ status: "🟢 Signal Bot online", timestamp: new Date().toISOString() });
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => console.log(`🚀 Bot rodando na porta ${PORT}`));
