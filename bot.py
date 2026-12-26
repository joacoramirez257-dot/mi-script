import os
import threading
import paramiko
from flask import Flask
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from gtts import gTTS

# --- CONFIGURACIÓN DESDE VARIABLES DE ENTORNO (RENDER) ---
TOKEN = os.environ.get("9206385025:AAHzB9ptz7Q0gr26dD-wVE-kZR_pW1IszNw")
ADMIN_ID = int(os.environ.get("8703701059", "0"))  # Tu ID numérico de Telegram

# Datos de tu VPS
VPS_IP = os.environ.get("VPS_IP")
VPS_USER = os.environ.get("VPS_USER", "root")
VPS_PASS = os.environ.get("VPS_PASS")

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

# --- SERVIDOR WEB PARA UPTIMEROBOT ---
@app.route('/')
def home():
    return "Bot activo y funcionando correctamente."

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

# --- FUNCIÓN PARA EJECUTAR COMANDOS EN EL VPS ---
def ejecutar_ssh(comando):
    try:
        cliente = paramiko.SSHClient()
        cliente.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        cliente.connect(VPS_IP, username=VPS_USER, password=VPS_PASS, timeout=10)
        stdin, stdout, stderr = cliente.exec_command(comando)
        salida = stdout.read().decode('utf-8').strip()
        cliente.close()
        return salida if salida else "Comando ejecutado sin salida."
    except Exception as e:
        return f"Error de conexión SSH: {e}"

# --- MENÚ PRINCIPAL CON BOTONES ---
def menu_principal():
    markup = InlineKeyboardMarkup(row_width=2)
    btn1 = InlineKeyboardButton("🔑 Generar Key / SSH", callback_data="gen_key")
    btn2 = InlineKeyboardButton("📊 Estado del VPS", callback_data="status_vps")
    btn3 = InlineKeyboardButton("👥 Usuarios Online", callback_data="online_vps")
    btn4 = InlineKeyboardButton("🔄 Reiniciar Servicios", callback_data="reboot_srv")
    btn5 = InlineKeyboardButton("🔊 Prueba de Voz", callback_data="voz_test")
    markup.add(btn1, btn2, btn3, btn4, btn5)
    return markup

@bot.message_handler(commands=['start', 'menu'])
def enviar_bienvenida(message):
    if message.from_user.id != 8703701059:
        bot.reply_to(message, "⛔ Acceso denegado. Solo el administrador puede usar este panel.")
        return
    bot.send_message(
        message.chat.id,
        "🛠 **Panel de Control VPS & Bot**\nSelecciona una opción:",
        parse_mode="Markdown",
        reply_markup=menu_principal()
    )

# --- RESPUESTAS DE LOS BOTONES ---
@bot.callback_query_handler(func=lambda call: True)
def manejar_botones(call):
    if call.from_user.id != 8703701059:
        bot.answer_callback_query(call.id, "No autorizado.")
        return

    if call.data == "status_vps":
        bot.answer_callback_query(call.id, "Consultando servidor...")
        info = ejecutar_ssh("free -h | awk '/^Mem:/ {print \"RAM: \" $3 \"/\" $2}' && uptime -p")
        bot.send_message(call.message.chat.id, f"📊 **Estado del VPS:**\n`{info}`", parse_mode="Markdown")

    elif call.data == "online_vps":
        bot.answer_callback_query(call.id, "Revisando conexiones...")
        online = ejecutar_ssh("ps -u | grep sshd | wc -l")
        bot.send_message(call.message.chat.id, f"👥 **Procesos SSH activos:** `{online}`", parse_mode="Markdown")

    elif call.data == "gen_key":
        bot.answer_callback_query(call.id, "Generando acceso...")
        # Aquí puedes conectar tu script propio de creación de usuarios/keys
        resultado = ejecutar_ssh("echo 'Key generada: VIP-'$RANDOM")
        bot.send_message(call.message.chat.id, f"✅ `{resultado}`", parse_mode="Markdown")

    elif call.data == "reboot_srv":
        bot.answer_callback_query(call.id, "Reiniciando SSH...")
        ejecutar_ssh("systemctl restart ssh")
        bot.send_message(call.message.chat.id, "🔄 Servicio SSH reiniciado correctamente.")

    elif call.data == "voz_test":
        bot.answer_callback_query(call.id, "Generando audio...")
        tts = gTTS(text="Sistema activo y conectado al servidor principal.", lang='es')
        tts.save("aviso.mp3")
        with open("aviso.mp3", "rb") as audio:
            bot.send_voice(call.message.chat.id, audio)

# --- ARRANQUE ---
if __name__ == "__main__":
    threading.Thread(target=run_web).start()
    bot.infinity_polling()
