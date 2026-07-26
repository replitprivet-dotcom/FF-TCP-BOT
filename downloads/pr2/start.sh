#!/bin/bash

# ─── Set root password ───────────────────────────────────────────
echo "root:maha77" | chpasswd

# ─── Set prompt ──────────────────────────────────────────────────
echo "export PS1='\[\033[01;32m\]root@\h\[\033[00m\]:\[\033[01;34m\]\w\[\033[00m\]\$ '" >> /root/.bashrc

# ─── Start SSH server ────────────────────────────────────────────
mkdir -p /run/sshd
/usr/sbin/sshd
echo "[✓] SSH server started"

# ─── Resolve Railway TCP Proxy IP for port 22 ────────────────────
echo ""
echo "=============================="
echo "  Railway TCP Proxy Info"
echo "=============================="

if [ -n "$RAILWAY_TCP_PROXY_DOMAIN" ]; then
    PROXY_IP=$(dig "$RAILWAY_TCP_PROXY_DOMAIN" +short | head -1)
    echo "Proxy Domain : $RAILWAY_TCP_PROXY_DOMAIN"
    echo "Proxy Port   : $RAILWAY_TCP_PROXY_PORT"
    echo "Resolved IP  : $PROXY_IP"
    echo ""
    echo "SSH Command  : ssh root@$PROXY_IP -p $RAILWAY_TCP_PROXY_PORT"
    echo "OR           : ssh root@$RAILWAY_TCP_PROXY_DOMAIN -p $RAILWAY_TCP_PROXY_PORT"
    echo "Password     : maha77"

    # Save info to file so it shows on terminal login too
    cat > /etc/ssh_info <<EOF

==============================
  SSH Access Info
==============================
Host   : $RAILWAY_TCP_PROXY_DOMAIN
IP     : $PROXY_IP
Port   : $RAILWAY_TCP_PROXY_PORT
User   : root
Pass   : maha77

SSH Command:
  ssh root@$RAILWAY_TCP_PROXY_DOMAIN -p $RAILWAY_TCP_PROXY_PORT

==============================
EOF
else
    echo "[!] RAILWAY_TCP_PROXY_DOMAIN not set."
    echo "    Railway pe TCP Proxy enable karo port 22 ke liye."
    echo ""
    echo "    Tab ye automatically IP resolve karega."
fi

echo "=============================="
echo ""

# ─── Start Docker daemon ─────────────────────────────────────────
dockerd > /var/log/docker.log 2>&1 &
echo "[✓] Docker daemon starting..."
sleep 5

# ─── Start Web Terminal (ttyd) ───────────────────────────────────
echo "[✓] Web terminal starting on port $PORT"
echo "    Username : root"
echo "    Password : maha77"
echo ""
/bin/ttyd -p "$PORT" -c root:maha77 /bin/bash
