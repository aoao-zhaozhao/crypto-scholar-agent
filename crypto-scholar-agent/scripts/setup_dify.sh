#!/bin/bash
# ═══════════════════════════════════════════════════════════════
# Dify 本地部署脚本 — Ubuntu 20.04/22.04
# 用法: bash setup_dify.sh
# ═══════════════════════════════════════════════════════════════

set -e

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
log()  { echo -e "${GREEN}[OK]${NC} $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
err()  { echo -e "${RED}[ERR]${NC} $1"; exit 1; }

echo "============================================"
echo "  Dify 本地部署 — Ubuntu"
echo "============================================"

# ── 1. 检查系统资源 ──────────────────────────────────────
echo ""
echo "[1/6] 检查系统资源..."
RAM_KB=$(grep MemTotal /proc/meminfo | awk '{print $2}')
RAM_GB=$((RAM_KB / 1024 / 1024))
CPU_CORES=$(nproc)
DISK_GB=$(df -BG / | tail -1 | awk '{print $4}' | sed 's/G//')

echo "   CPU: ${CPU_CORES} 核"
echo "   内存: ${RAM_GB} GB"
echo "   磁盘: ${DISK_GB} GB 可用"

if [ "$RAM_GB" -lt 4 ]; then
    warn "内存不足 4GB，Dify 可能运行缓慢（建议关机后给虚拟机分配 ≥6GB）"
fi
if [ "$DISK_GB" -lt 20 ]; then
    warn "磁盘空间不足 20GB，建议扩充虚拟机磁盘"
fi

# ── 2. 安装 Docker ───────────────────────────────────────
echo ""
echo "[2/6] 安装 Docker..."

if command -v docker &> /dev/null; then
    log "Docker 已安装: $(docker --version)"
else
    # 使用阿里云镜像加速（大陆用户）
    curl -fsSL https://mirrors.aliyun.com/docker-ce/linux/ubuntu/gpg 2>/dev/null | \
        sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg 2>/dev/null || \
        curl -fsSL https://download.docker.com/linux/ubuntu/gpg | \
        sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

    echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] \
https://mirrors.aliyun.com/docker-ce/linux/ubuntu $(lsb_release -cs) stable" | \
        sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

    sudo apt update -qq
    sudo apt install -y -qq docker-ce docker-ce-cli containerd.io docker-compose-plugin
    sudo usermod -aG docker "$USER"
    log "Docker 安装完成"
fi

# ── 3. 配置 Docker 镜像加速 ──────────────────────────────
echo ""
echo "[3/6] 配置 Docker 国内镜像加速..."
sudo mkdir -p /etc/docker
sudo tee /etc/docker/daemon.json > /dev/null <<'EOF'
{
  "registry-mirrors": [
    "https://docker.1ms.run",
    "https://docker.xuanyuan.me"
  ]
}
EOF
sudo systemctl restart docker 2>/dev/null || true
log "镜像加速已配置"

# ── 4. 克隆 Dify ─────────────────────────────────────────
echo ""
echo "[4/6] 克隆 Dify 源码..."
DIFY_DIR="$HOME/dify"
if [ -d "$DIFY_DIR" ]; then
    log "Dify 目录已存在，跳过 clone"
    cd "$DIFY_DIR"
    git pull --ff-only 2>/dev/null || true
else
    git clone https://github.com/langgenius/dify.git "$DIFY_DIR"
    cd "$DIFY_DIR"
    log "Dify 克隆完成"
fi

# ── 5. 配置 ──────────────────────────────────────────────
echo ""
echo "[5/6] 配置 Dify..."
cd "$DIFY_DIR/docker"

# 如果 .env 不存在则创建
if [ ! -f .env ]; then
    cp .env.example .env
    # 生成随机密钥
    SECRET_KEY=$(openssl rand -hex 32)
    sed -i "s/^SECRET_KEY=.*/SECRET_KEY=${SECRET_KEY}/" .env
    log ".env 已创建"
else
    log ".env 已存在，跳过"
fi

# ── 6. 启动 Dify ─────────────────────────────────────────
echo ""
echo "[6/6] 启动 Dify（首次启动需拉取镜像，约 5-10 分钟）..."
sudo docker compose up -d

echo ""
echo "============================================"
echo "  Dify 部署完成！"
echo "============================================"
echo ""
echo "  访问地址: http://localhost"
echo "  （如果在虚拟机里，用 curl http://localhost 测试）"
echo ""
echo "  首次访问会进入初始化页面，设置管理员账号即可。"
echo ""
echo "  如果从 Windows 主机访问:"
echo "    - 查看虚拟机 IP: ip addr show | grep 'inet '"
echo "    - Windows 浏览器打开 http://<虚拟机IP>"
echo ""
echo "  下一步: 导入密码学 Agent DSL 工作流"
echo "    → 见 crypto-scholar-agent/dify/ 目录"
echo ""
