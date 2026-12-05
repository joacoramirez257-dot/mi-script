import sqlite3
import hashlib
import time
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, CallbackQueryHandler, MessageHandler, filters
from flask import Flask, request
import threading

# ======================
# ✅ DATOS DE TU BOT
# ======================
BOT_TOKEN = "9170655011:AAErJIMlCiq2nECiuNQK7lw30YvfyCKJzUg"
ADMIN_ID = 8703701059
NOMBRE_SCRIPT = "AmazonKey"
URL_INSTALADOR = "https://raw.githubusercontent.com/joacoramirez257-dot/mi-script/ffd506805bf2cdbe2a6276dcb7863ff50f5703c4/instalar.sh"
NOMBRE_ARCHIVO = "amazonkey"

# CREAR BASE DE DATOS
def crear_db():
    conn = sqlite3.connect("keys.db")
    cursor = conn.cursor()
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS keys (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        key_code TEXT UNIQUE,
        slogan TEXT,
        chat_id INTEGER,
        fecha TEXT
    )
    ''')
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS administradores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        telegram_id INTEGER UNIQUE,
        nombre TEXT
    )
    ''')
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS cupones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo TEXT UNIQUE,
        dias INTEGER,
        usado INTEGER DEFAULT 0
    )
    ''')
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER UNIQUE,
        nombre TEXT,
        dias_restantes INTEGER DEFAULT 0
    )
    ''')
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS vps_usuario (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER,
        ip TEXT,
        dominio TEXT
    )
    ''')
    cursor.execute("INSERT OR IGNORE INTO administradores (telegram_id, nombre) VALUES (?, 'ADMIN_PRINCIPAL')",(ADMIN_ID,))
    conn.commit()
    conn.close()

# COMPROBAR SI ES ADMIN
def es_admin(id_user):
    conn = sqlite3.connect("keys.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM administradores WHERE telegram_id=?",(id_user,))
    res = cursor.fetchone()
    conn.close()
    return res is not None

# CONTAR INSTALACIONES DE UN USUARIO
def contar_instalaciones(id_user):
    conn = sqlite3.connect("keys.db")
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM keys WHERE chat_id=?",(id_user,))
    cant = cursor.fetchone()[0]
    conn.close()
    return cant

# MENÚ USUARIO NORMAL
def menu_usuario():
    botones = [
        [InlineKeyboardButton("🔑 Key Auto", callback_data="key_auto"), InlineKeyboardButton("🔒 Key Manual", callback_data="key_manual")],
        [InlineKeyboardButton("👤 Mi Cuenta y Estado", callback_data="mi_cuenta")],
        [InlineKeyboardButton("🌐 Mis Dominio y VPS", callback_data="mis_vps")],
        [InlineKeyboardButton("🎟️ Canjear Cupón", callback_data="cupon"), InlineKeyboardButton("🎁 Ganar Días", callback_data="ganar_dias")]
    ]
    return InlineKeyboardMarkup(botones)

# MENÚ ADMIN
def menu_admin():
    botones = [
        [InlineKeyboardButton("🔑 Key Auto", callback_data="key_auto"), InlineKeyboardButton("🔒 Key Manual", callback_data="key_manual")],
        [InlineKeyboardButton("👤 Mi Cuenta y Estado", callback_data="mi_cuenta")],
        [InlineKeyboardButton("🌐 Mis Dominio y VPS", callback_data="mis_vps")],
        [InlineKeyboardButton("🎟️ Canjear Cupón", callback_data="cupon"), InlineKeyboardButton("🎁 Ganar Días", callback_data="ganar_dias")],
        [InlineKeyboardButton("⚙️ Configuración", callback_data="configuracion")]
    ]
    return InlineKeyboardMarkup(botones)

# SUBMENU CONFIGURACIÓN ADMIN
def menu_config():
    botones = [
        [InlineKeyboardButton("➕ Agregar Admin", callback_data="agregar_admin")],
        [InlineKeyboardButton("➖ Eliminar Admin", callback_data="borrar_admin")],
        [InlineKeyboardButton("📋 Ver todas las claves", callback_data="ver_claves")],
        [InlineKeyboardButton("🎫 Crear Cupón", callback_data="crear_cupon")],
        [InlineKeyboardButton("🔙 Volver al Menú Principal", callback_data="volver_start")]
    ]
    return InlineKeyboardMarkup(botones)

# /START
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    nombre = update.effective_user.first_name
    instalaciones = contar_instalaciones(chat_id)
    if es_admin(chat_id):
        texto = f"""👋 Hola {nombre}
🎖️ Rol: ADMIN
🚀 Instalaciones activas: {instalaciones}
──────────────────────
👤 Admin: @{update.effective_user.username}
👇 Selecciona una opción:"""
        await update.message.reply_text(texto, reply_markup=menu_admin())
    else:
        texto = f"""👋 Hola {nombre}
🎖️ Rol: CLIENTE
🚀 Instalaciones activas: {instalaciones}
──────────────────────
👤 Admin: @TU_USUARIO_TELEGRAM
👇 Selecciona una opción:"""
        await update.message.reply_text(texto, reply_markup=menu_usuario())

# MANEJADOR DE BOTONES
async def boton_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.from_user.id
    dato = query.data

    if dato == "volver_start":
        instalaciones = contar_instalaciones(chat_id)
        if es_admin(chat_id):
            texto = f"""👋 Hola {query.from_user.first_name}
🎖️ Rol: ADMIN
🚀 Instalaciones activas: {instalaciones}
──────────────────────
👤 Admin: @{query.from_user.username}
👇 Selecciona una opción:"""
            await query.message.reply_text(texto, reply_markup=menu_admin())
        else:
            texto = f"""👋 Hola {query.from_user.first_name}
🎖️ Rol: CLIENTE
🚀 Instalaciones activas: {instalaciones}
──────────────────────
👤 Admin: @TU_USUARIO_TELEGRAM
👇 Selecciona una opción:"""
            await query.message.reply_text(texto, reply_markup=menu_usuario())

    elif dato == "key_auto":
        if not es_admin(chat_id):
            await query.message.reply_text("❌ No estás autorizado para generar claves")
            return
        slogan = NOMBRE_SCRIPT
        raw = f"{time.time()}-{slogan}-{chat_id}".encode()
        key_generada = hashlib.md5(raw).hexdigest()
        fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = sqlite3.connect("keys.db")
        cursor = conn.cursor()
        cursor.execute("INSERT INTO keys (key_code, slogan, chat_id, fecha) VALUES (?, ?, ?, ?)",
                       (key_generada, slogan, chat_id, fecha))
        conn.commit()
        num_key = cursor.lastrowid
        conn.close()

        comando_instalador = f"wget -4 -O {NOMBRE_ARCHIVO} {URL_INSTALADOR} && chmod +x {NOMBRE_ARCHIVO} && sudo ./{NOMBRE_ARCHIVO} {key_generada}"

        texto = f"""🔥 KEY - {NOMBRE_SCRIPT}
N° Key: {num_key}
Slogan: {slogan}
ID: {chat_id}
🔑 Key Generada:
`{key_generada}`

📥 Instalador (Copia y pega en tu VPS Ubuntu):
`{comando_instalador}`

🐧 Ubuntu Recomendado: 22.04, 24.04
"""
        await query.message.reply_text(texto, parse_mode="Markdown")

    elif dato == "key_manual":
        await query.message.reply_text("📩 Tu solicitud fue enviada, el administrador te entregará tu Key pronto!")

    elif dato == "configuracion":
        if not es_admin(chat_id):
            await query.message.reply_text("❌ No autorizado")
            return
        texto = """⚙️ MENÚ DE CONFIGURACIÓN ADMIN
➕ Agregar nuevo Administrador
➖ Eliminar Administrador
📋 Ver todas las claves generadas
🎫 Crear Cupones para canjear días
"""
        await query.message.reply_text(texto, reply_markup=menu_config())

    elif dato == "agregar_admin":
        context.user_data["accion"] = "agregar_admin"
        await query.message.reply_text("➕ Enviame el ID de Telegram de la persona que querés agregar como administrador:")

    elif dato == "borrar_admin":
        context.user_data["accion"] = "borrar_admin"
        await query.message.reply_text("➖ Enviame el ID de Telegram del administrador que querés eliminar:")

    elif dato == "ver_claves":
        conn = sqlite3.connect("keys.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM keys")
        todas = cursor.fetchall()
        conn.close()
        if len(todas) ==0:
            await query.message.reply_text("📋 Todavía no se generó ninguna clave")
        else:
            texto = "📋 LISTA DE CLAVES:\n"
            for fila in todas:
                texto += f"ID:{fila[0]} | KEY:{fila[1]} | USUARIO:{fila[3]} | FECHA:{fila[4]}\n"
            await query.message.reply_text(texto)

    elif dato == "crear_cupon":
        context.user_data["accion"] = "crear_cupon"
        await query.message.reply_text("🎫 Escribí el código del cupón y la cantidad de días separado por espacio (Ejemplo: CUPON10 10):")

    elif dato == "cupon":
        context.user_data["accion"] = "canjear_cupon"
        await query.message.reply_text("🎟️ Enviame tu código de cupón para canjear tus días:")

    elif dato == "ganar_dias":
        conn = sqlite3.connect("keys.db")
        cursor = conn.cursor()
        cursor.execute("SELECT dias_restantes FROM usuarios WHERE chat_id=?",(chat_id,))
        res = cursor.fetchone()
        conn.close()
        dias = res[0] if res else 0
        await query.message.reply_text(f"🎁 Tus días disponibles actualmente: {dias} días")

    elif dato == "mi_cuenta":
        conn = sqlite3.connect("keys.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM keys WHERE chat_id=? ORDER BY id DESC LIMIT 1", (chat_id,))
        datos = cursor.fetchone()
        conn.close()
        if datos:
            texto = f"""👤 TU CUENTA
ID Telegram: {chat_id}
Última Key Generada:
`{datos[1]}`
Fecha: {datos[4]}
"""
        else:
            texto = "❌ Todavía no generaste ninguna Key"
        await query.message.reply_text(texto, parse_mode="Markdown")

    elif dato == "mis_vps":
        conn = sqlite3.connect("keys.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM vps_usuario WHERE chat_id=?",(chat_id,))
        lista_vps = cursor.fetchall()
        conn.close()
        botones_vps = [
            [InlineKeyboardButton("➕ Agregar VPS/Dominio", callback_data="agregar_vps")],
            [InlineKeyboardButton("🔙 Volver al Menú Principal", callback_data="volver_start")]
        ]
        if len(lista_vps) > 0:
            texto = "🌐 TUS VPS Y DOMINIOS:\n"
            for v in lista_vps:
                texto += f"IP: {v[2]} | Dominio: {v[3]}\n"
        else:
            texto = "🌐 No tenés ninguna VPS o Dominio registrado todavía"
        await query.message.reply_text(texto, reply_markup=InlineKeyboardMarkup(botones_vps))

    elif dato == "agregar_vps":
        context.user_data["accion"] = "agregar_vps"
        await query.message.reply_text("🌐 Enviame tu IP y tu dominio separados por espacio (Ejemplo: 1.1.1.1 midominio.com):")

# LEER MENSAJES DE TEXTO
async def recibir_texto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    texto_recibido = update.message.text
    accion = context.user_data.get("accion", None)
    if accion is None:
        return
    conn = sqlite3.connect("keys.db")
    cursor = conn.cursor()

    if accion == "agregar_admin":
        try:
            id_nuevo_admin = int(texto_recibido)
            cursor.execute("INSERT OR IGNORE INTO administradores (telegram_id, nombre) VALUES (?, 'ADMIN')",(id_nuevo_admin,))
            conn.commit()
            await update.message.reply_text("✅ Administrador agregado correctamente!")
        except:
            await update.message.reply_text("❌ Error, enviá solo el número ID de Telegram")

    elif accion == "borrar_admin":
        try:
            id_borrar = int(texto_recibido)
            if id_borrar == ADMIN_ID:
                await update.message.reply_text("❌ No podés eliminar al administrador principal")
            else:
                cursor.execute("DELETE FROM administradores WHERE telegram_id=?",(id_borrar,))
                conn.commit()
                await update.message.reply_text("✅ Administrador eliminado!")
        except:
            await update.message.reply_text("❌ Error, enviá solo el número ID")

    elif accion == "crear_cupon":
        partes = texto_recibido.split()
        if len(partes) ==2:
            cod = partes[0]
            dias_cupon = int(partes[1])
            cursor.execute("INSERT OR IGNORE INTO cupones (codigo, dias) VALUES (?,?)",(cod,dias_cupon))
            conn.commit()
            await update.message.reply_text(f"✅ Cupón creado! Código: {cod} | Días: {dias_cupon}")
        else:
            await update.message.reply_text("❌ Formato incorrecto, ejemplo: CUPON10 10")

    elif accion == "canjear_cupon":
        cod_cupon = texto_recibido
        cursor.execute("SELECT * FROM cupones WHERE codigo=? AND usado=0",(cod_cupon,))
        res_cupon = cursor.fetchone()
        if res_cupon is None:
            await update.message.reply_text("❌ Cupón inválido o ya usado")
        else:
            dias_sumar = res_cupon[2]
            cursor.execute("INSERT OR IGNORE INTO usuarios (chat_id, nombre, dias_restantes) VALUES (?, ?, 0)",(chat_id, update.effective_user.first_name))
            cursor.execute("UPDATE usuarios SET dias_restantes = dias_restantes + ? WHERE chat_id=?",(dias_sumar, chat_id))
            cursor.execute("UPDATE cupones SET usado=1 WHERE codigo=?",(cod_cupon,))
            conn.commit()
            await update.message.reply_text(f"✅ ¡Felicidades! Canjeaste {dias_sumar} días extra")

    elif accion == "agregar_vps":
        partes = texto_recibido.split()
        if len(partes) ==2:
            ip_vps = partes[0]
            dom_vps = partes[1]
            cursor.execute("INSERT INTO vps_usuario (chat_id, ip, dominio) VALUES (?, ?, ?)",(chat_id, ip_vps, dom_vps))
            conn.commit()
            await update.message.reply_text("✅ Tu VPS y Dominio se guardaron correctamente!")
        else:
            await update.message.reply_text("❌ Formato incorrecto, ejemplo: 1.1.1.1 midominio.com")
    conn.close()
    context.user_data["accion"] = None

# SERVIDOR WEB PARA VALIDAR CLAVES
app = Flask(__name__)

@app.route('/validar')
def validar_key():
    clave = request.args.get("key")
    conn = sqlite3.connect("keys.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM keys WHERE key_code=?",(clave,))
    resultado = cursor.fetchone()
    conn.close()
    if resultado:
        return "OK"
    else:
        return "ERROR"

def arrancar_flask():
    app.run(host="0.0.0.0", port=5000)

if __name__ == "__main__":
    crear_db()
    hilo_flask = threading.Thread(target=arrancar_flask, daemon=True)
    hilo_flask.start()
    application = ApplicationBuilder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(boton_callback))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, recibir_texto))
    application.run_polling()
