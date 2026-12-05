#!/bin/bash
KEY_RECIBIDA="$1"

IP_SERVIDOR_BOT="172.31.38.65"
PUERTO="5000"

echo "🔑 Comprobando tu clave AmazonKey..."

RESPUESTA=$(curl -s "http://$IP_SERVIDOR_BOT:$PUERTO/validar?key=$KEY_RECIBIDA")

if [ "$RESPUESTA" == "OK" ]; then
    echo "✅ CLAVE VÁLIDA!"
else
    echo "❌ CLAVE INVÁLIDA O NO EXISTE"
    exit 1
fi

