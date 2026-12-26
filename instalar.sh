#!/bin/bash
API_URL="https://onrender.com"

if [ "$EUID" -ne 0 ]; then
    echo "❌ Ejecutá este script como root (sudo su)."
    exit 1
fi

clear
echo "=========================================="
echo "   INSTALADOR PANEL SSH + PUERTOS"
echo "=========================================="
read -p "Ingresá tu Key de activación: " USER_KEY

IP_ACTUAL=$(curl -s ifconfig.me)
RESPUESTA=$(curl -s "${API_URL}?key=${USER_KEY}&ip=${IP_ACTUAL}")

if [[ "$RESPUESTA" != *'"ok":true'* && "$RESPUESTA" != *'"ok": true'* ]]; then
    echo "❌ Key inválida, vencida o usada en otra IP."
    echo "Detalle: $RESPUESTA"
    exit 1
fi

echo "✅ Key validada. Configurando servicios y puertos..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y curl dropbear stunnel4 squid ufw net-tools python3

# 1. Configurar OpenSSH en puerto 22 y 2222
sed -i 's/#Port 22/Port 22/g' /etc/ssh/sshd_config
grep -q "^Port 2222" /etc/ssh/sshd_config || echo "Port 2222" >> /etc/ssh/sshd_config
grep -q "^AllowTcpForwarding yes" /etc/ssh/sshd_config || echo "AllowTcpForwarding yes" >> /etc/ssh/sshd_config
systemctl restart ssh 2>/dev/null || service ssh restart

# 2. Configurar Dropbear en puertos 442 y 143
cat << 'EOF' > /etc/default/dropbear
NO_START=0
DROPBEAR_PORT=442
DROPBEAR_EXTRA_ARGS="-p 143"
DROPBEAR_BANNER=""
EOF
systemctl enable dropbear 2>/dev/null
systemctl restart dropbear 2>/dev/null || service dropbear restart

# 3. Configurar Proxy WebSocket Python en puerto 80 y 8080
cat << 'EOF' > /usr/local/bin/ws-proxy.py
import socket, threading, select, sys

LISTENING_ADDR = '0.0.0.0'
LISTENING_PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 80
DEFAULT_HOST = '127.0.0.1:22'

class Server(threading.Thread):
    def __init__(self, host, port):
        threading.Thread.__init__(self)
        self.host = host
        self.port = port

    def run(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((self.host, self.port))
        s.listen(0)
        while True:
            c, addr = s.accept()
            ConnectionHandler(c).start()

class ConnectionHandler(threading.Thread):
    def __init__(self, client):
        threading.Thread.__init__(self)
        self.client = client

    def run(self):
        try:
            data = self.client.recv(4096)
            if not data:
                self.client.close()
                return
            target = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            host, port = DEFAULT_HOST.split(':')
            target.connect((host, int(port)))
            self.client.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n")
            if not data.startswith(b"GET "):
                target.sendall(data)
            sockets = [self.client, target]
            while True:
                r, _, e = select.select(sockets, [], sockets, 60)
                if e or not r:
                    break
                for sock in r:
                    chunk = sock.recv(4096)
                    if not chunk:
                        raise Exception("closed")
                    (target if sock is self.client else self.client).sendall(chunk)
        except Exception:
            pass
        finally:
            try: self.client.close()
            except: pass
            try: target.close()
            except: pass

if __name__ == '__main__':
    Server(LISTENING_ADDR, LISTENING_PORT).start()
    threading.Event().wait()
EOF

cat << 'EOF' > /etc/systemd/system/ws-80.service
[Unit]
Description=SSH WebSocket Port 80
After=network.target

[Service]
ExecStart=/usr/bin/python3 /usr/local/bin/ws-proxy.py 80
Restart=always

[Install]
WantedBy=multi-user.target
EOF

cat << 'EOF' > /etc/systemd/system/ws-8080.service
[Unit]
Description=SSH WebSocket Port 8080
After=network.target

[Service]
ExecStart=/usr/bin/python3 /usr/local/bin/ws-proxy.py 8080
Restart=always

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable ws-80 ws-8080
systemctl restart ws-80 ws-8080

# 4. Abrir puertos en UFW (si está instalado)
if command -v ufw >/dev/null 2>&1; then
    for p in 22 80 143 442 443 2222 8080 3128; do
        ufw allow ${p}/tcp >/dev/null 2>&1
    done
fi

# 5. Crear directorio para límites y el comando 'menu'
mkdir -p /etc/ssh-panel/limites

cat << 'EOF' > /usr/local/bin/menu
#!/bin/bash
IP=$(curl -s ifconfig.me)

ver_puertos() {
    echo "=========================================="
    echo "       PUERTOS ACTIVOS EN EL VPS"
    echo "=========================================="
    ss -tulpn | grep -E ':(22|80|143|442|443|2222|8080|3128)\b' | awk '{print "🟢 Puerto:", $5, "->", $7}'
    echo "=========================================="
}

while true; do
    clear
    echo "=========================================="
    echo "     PANEL ADMINISTRADOR SSH - VPS"
    echo "     IP: $IP"
    echo "=========================================="
    echo "1) Crear usuario SSH (con días y límite)"
    echo "2) Eliminar usuario SSH"
    echo "3) Ver usuarios SSH y vencimientos"
    echo "4) Ver conexiones activas y aplicar límite"
    echo "5) Ver puertos activos (SSH / Dropbear / WS)"
    echo "6) Reiniciar servicios (SSH / Dropbear / WS)"
    echo "0) Salir"
    echo "=========================================="
    read -p "Elegí una opción: " op
    case $op in
        1)
            read -p "Nombre de usuario: " user
            read -p "Contraseña: " pass
            read -p "Días de duración: " dias
            read -p "Límite de conexiones simultáneas (ej. 1 o 2): " lim
            exp=$(date -d "+${dias} days" +%Y-%m-%d)
            useradd -M -s /bin/false -e "$exp" "$user" 2>/dev/null
            echo "$user:$pass" | chpasswd
            echo "$lim" > "/etc/ssh-panel/limites/$user"
            echo ""
            echo "✅ USUARIO CREADO:"
            echo "   IP/Host : $IP"
            echo "   Usuario : $user"
            echo "   Clave   : $pass"
            echo "   Expira  : $exp"
            echo "   Límite  : $lim conexión(es)"
            echo "   Puertos : 22, 2222 (OpenSSH) | 143, 442 (Dropbear) | 80, 8080 (WS)"
            read -p "Enter para continuar..."
            ;;
        2)
            read -p "Usuario a eliminar: " user
            pkill -u "$user" 2>/dev/null
            userdel -f "$user" 2>/dev/null
            rm -f "/etc/ssh-panel/limites/$user"
            echo "🗑 Usuario '$user' eliminado."
            read -p "Enter para continuar..."
            ;;
        3)
            echo "--- Usuarios SSH registrados ---"
            printf "%-15s %-12s %-8s\n" "USUARIO" "EXPIRA" "LÍMITE"
            for u in $(awk -F: '$7 == "/bin/false" {print $1}' /etc/passwd); do
                exp=$(chage -l "$u" 2>/dev/null | grep "Account expires" | cut -d: -f2)
                lim=$(cat "/etc/ssh-panel/limites/$u" 2>/dev/null || echo "-")
                printf "%-15s %-12s %-8s\n" "$u" "$exp" "$lim"
            done
            read -p "Enter para continuar..."
            ;;
        4)
            echo "--- Conexiones activas ---"
            for u in $(awk -F: '$7 == "/bin/false" {print $1}' /etc/passwd); do
                act=$(ps -u "$u" 2>/dev/null | grep -E "sshd|dropbear" | wc -l)
                lim=$(cat "/etc/ssh-panel/limites/$u" 2>/dev/null || echo 99)
                echo "Usuario: $u | Conectados: $act / Límite: $lim"
                if [ "$act" -gt "$lim" ]; then
                    pkill -u "$u"
                    echo "⚠️ Se desconectó a $u por superar el límite ($lim)."
                fi
            done
            read -p "Enter para continuar..."
            ;;
        5)
            ver_puertos
            read -p "Enter para continuar..."
            ;;
        6)
            systemctl restart ssh dropbear ws-80 ws-8080
            echo "🔄 Servicios reiniciados."
            read -p "Enter para continuar..."
            ;;
        0) exit 0 ;;
        *) echo "Opción inválida"; sleep 1 ;;
    esac
done
EOF

chmod +x /usr/local/bin/menu
echo ""
echo "✅ ¡INSTALACIÓN COMPLETA!"
echo "👉 Escribí 'menu' en cualquier momento para administrar tus servidores SSH."
