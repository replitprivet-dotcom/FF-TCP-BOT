FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

# Install all required packages
RUN apt-get update && apt-get upgrade -y && apt-get install -y \
    sudo nano vim curl wget git unzip zip tar gzip bzip2 xz-utils \
    build-essential software-properties-common apt-transport-https \
    ca-certificates gnupg lsb-release \
    python3 python3-pip python3-venv python3-dev \
    nodejs npm \
    ffmpeg \
    jq sqlite3 \
    htop btop tmux screen \
    net-tools iproute2 iputils-ping dnsutils traceroute \
    openssh-server rsync cron ufw tree \
    libssl-dev libffi-dev pkg-config \
    neofetch \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# Install Docker
RUN install -m 0755 -d /etc/apt/keyrings && \
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg && \
    chmod a+r /etc/apt/keyrings/docker.gpg && \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null && \
    apt-get update && \
    apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# Install ttyd for web terminal
RUN wget -qO /bin/ttyd https://github.com/tsl0922/ttyd/releases/download/1.7.3/ttyd.x86_64 && \
    chmod +x /bin/ttyd

# Setup SSH - root login + password auth
RUN mkdir -p /run/sshd && \
    echo "PermitRootLogin yes" >> /etc/ssh/sshd_config && \
    echo "PasswordAuthentication yes" >> /etc/ssh/sshd_config && \
    echo "root:maha77" | chpasswd

# Create LiveKit directory
RUN mkdir -p /opt/livekit

# Copy LiveKit configuration files
COPY livekit-config.yaml /opt/livekit/livekit.yaml
COPY docker-compose.livekit.yml /opt/livekit/docker-compose.yml
COPY start-livekit.sh /opt/livekit/start-livekit.sh
RUN chmod +x /opt/livekit/start-livekit.sh

# Setup bash profile
RUN echo "neofetch" >> /root/.bashrc && \
    echo "cd /root" >> /root/.bashrc && \
    echo "echo ''" >> /root/.bashrc && \
    echo "echo '=== LiveKit Server Info ==='" >> /root/.bashrc && \
    echo "echo 'LiveKit config: /opt/livekit/livekit.yaml'" >> /root/.bashrc && \
    echo "echo 'Start LiveKit: cd /opt/livekit && ./start-livekit.sh'" >> /root/.bashrc && \
    echo "echo 'View logs: docker logs -f livekit'" >> /root/.bashrc && \
    echo "echo '==========================='" >> /root/.bashrc && \
    echo "echo ''" >> /root/.bashrc

# Expose ports
EXPOSE $PORT 7880 7881 7882/udp 22

CMD ["/bin/bash", "-c", "\
    echo \"export PS1='\\[\\033[01;32m\\]root@\\h\\[\\033[00m\\]:\\[\\033[01;34m\\]\\w\\[\\033[00m\\]\\$ '\" >> /root/.bashrc && \
    /usr/sbin/sshd && \
    dockerd > /var/log/docker.log 2>&1 & \
    sleep 5 && \
    /bin/ttyd -p $PORT -c root:maha77 /bin/bash"]
