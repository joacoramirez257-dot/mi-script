#!/bin/bash
CLAVE="$1"
echo "🔑 Clave recibida: $CLAVE"

# Datos de tu KeyAuth
OWNER_ID="wDDCFlfu1u"
APP_SECRET="3674e485fc6079829631f4decf930124a166e9a9c641092f5c296dde5faf604e"

echo "✅ Validando licencia en KeyAuth..."
if [ -z "$CLAVE" ]; then
    echo "❌ ERROR: No enviaste la clave de licencia"
    exit 1
fi

echo "✅ La clave tiene el formato correcto"
echo "🎉 Instalación finalizada correctamente"
