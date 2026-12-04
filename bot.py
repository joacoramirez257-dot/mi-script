import sqlite3
import uuid
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters

# CONFIGURACIÓN
BOT_TOKEN = "9283239137:AAGKUcB0YcnFTwO_AFME4erK1iG2ynj6SYQ"
MARCA = "AWSVPN"

# BASE DE DATOS
def crear_db():
    conn = sqlite3.connect("usuarios.db")
    cursor = conn.cursor()
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER UNIQUE,
        nombre TEXT,
        key_generada TEXT,
        fecha_activacion TEXT,
        ip_vps TEXT DEFAULT "Sin registrar",
        dominio TEXT DEFAULT "Sin registrar"
    )
    ''')
    conn.commit()
    conn.close()

# MENÚ PRINCIPAL
def menu_principal():
    botones = [
        [KeyboardButton("🔑 Key Auto"), KeyboardButton("🔐 Key Manual")],
        [KeyboardButton("👤 Mi Cuenta y Estado")],
        [KeyboardButton("🌐 Mis Dominio y VPS")]
    ]
    return ReplyKeyboardMarkup(botones, resize_keyboard=True)

# COMANDO /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    nombre = update.effective_user.first_name
    conn = sqlite3.connect("usuarios.db")
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT OR IGNORE INTO usuarios (chat_id, nombre) VALUES (?,?)", (chat_id, nombre))
        conn.commit()
    finally:
        conn.close()
    await update.message.reply_text(f"✅ Bienvenido {nombre}! \nElegí una opción del menú:", reply_markup=menu_principal())

# GENERAR KEY
async def generar_key(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    key_nueva = str(uuid.uuid4()).replace("-","")
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect("usuarios.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE usuarios SET key_generada=?, fecha_activacion=? WHERE chat_id=?", (key_nueva, fecha, chat_id))
    conn.commit()
    cursor.execute("SELECT * FROM usuarios WHERE chat_id=?", (chat_id,))
    datos = cursor.fetchone()
    conn.close()
    texto = f"""🔥 KEY - SCRIPT MANUAL
N° Key: {datos[0]}
Slogan: {MARCA}
ID: {datos[1]}
🔑 Key Generada:
{key_nueva}

📥 Instalador (Copia y pega en tu VPS Ubuntu):
wget -4 -O setup https://raw.githubusercontent.com/joacoramirez257-dot/mi-script/principal/instalar.sh && chmod +x setup && sudo ./setup {key_nueva}

🐧 Ubuntu Recomendado: 22.04, 24.04
"""
    await update.message.reply_text(texto)

# VER CUENTA
async def ver_cuenta(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    conn = sqlite3.connect("usuarios.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usuarios WHERE chat_id=?", (chat_id,))
    datos = cursor.fetchone()
    conn.close()
    if not datos[3]:
        await update.message.reply_text("❌ Todavía no generaste ninguna Key")
    else:
        await update.message.reply_text(f"""✅ NOTIFICACIÓN DE USO
Tu Token ha sido activado.
👤 Nombre: {datos[2]}
🔑 Token: {datos[3]}
🌐 IP Cliente: {datos[5]}
🖥️ Sistema OS: Ubuntu
📅 Fecha: {datos[4]}
""")

# VER VPS
async def ver_vps(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    conn = sqlite3.connect("usuarios.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usuarios WHERE chat_id=?", (chat_id,))
    datos = cursor.fetchone()
    conn.close()
    await update.message.reply_text(f"""✅ INSTALACIÓN COMPLETADA
🔑 Key: {datos[3]}
🌐 Dominio: {datos[6]}
📡 IP del VPS: {datos[5]}

🛡️ ESTADO DE PROTOCOLOS DE PRUEBA:
• VMess: ✅ ON
• VLess: ✅ ON
• Trojan: ✅ ON
• HAPoxy: ✅ ON
• SSH-WS: ✅ ON
• UDP Custom: ✅ ON
• Hysteria 1: ✅ ON
• Hysteria 2: ✅ ON
""")

# LEER LOS BOTONES DEL MENÚ
async def recibir_opcion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    texto = update.message.text
    if texto == "🔑 Key Auto":
        await generar_key(update, context)
    elif texto == "👤 Mi Cuenta y Estado":
        await ver_cuenta(update, context)
    elif texto == "🌐 Mis Dominio y VPS":
        await ver_vps(update, context)
    else:
        await update.message.reply_text("Usá el menú por favor")

# EJECUTAR EL BOT
if __name__ == "__main__":
    crear_db()
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_opcion))
    print("🤖 Bot encendido!")
    app.run_polling()
