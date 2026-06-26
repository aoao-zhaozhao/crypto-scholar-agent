# Dify 虚拟机部署指南

## 架构图

```
┌─────────────────────────────────────────────────────┐
│  Windows 主机 (你的电脑)                              │
│                                                     │
│  F:\Codex\CryptoAgent：面向密码学的智能体\             │
│  ├── src/agent.py         ← LightRAG 本地 Agent     │
│  ├── dify/crypto-scholar-workflow.yml  ← DSL 工作流  │
│  ├── dify/system_prompt.py           ← 系统提示词    │
│  └── scripts/setup_dify.sh          ← Dify 部署脚本  │
│                                                     │
│  ┌──────────────────────────────┐                    │
│  │  Ubuntu 20.04 虚拟机          │                    │
│  │                              │                    │
│  │  Docker                      │                    │
│  │  ├── Dify API (Python)       │                    │
│  │  ├── Dify Web (Next.js)      │                    │
│  │  ├── PostgreSQL              │                    │
│  │  ├── Redis                   │                    │
│  │  └── Weaviate (向量库)        │                    │
│  │                              │                    │
│  │  http://<虚拟机IP>            │ ← Windows 浏览器访问 │
│  └──────────────────────────────┘                    │
└─────────────────────────────────────────────────────┘
```

## 第一步：启动虚拟机

```bash
# 打开 VMware / VirtualBox，启动 Ubuntu 20
# 建议先关机调整配置:
#   - 内存 ≥ 6GB（Dify 最低 4GB）
#   - CPU  ≥ 2 核
#   - 磁盘 ≥ 30GB
```

## 第二步：把部署脚本传进虚拟机

### 方式 A：VMware 共享文件夹（推荐）

```bash
# 1. VMware → 虚拟机设置 → 选项 → 共享文件夹 → 添加
#    主机路径: F:\Codex\CryptoAgent：面向密码学的智能体
#    挂载点:   /mnt/hgfs/crypto-agent

# 2. 虚拟机内执行:
sudo mkdir -p /mnt/hgfs/crypto-agent
sudo vmhgfs-fuse .host:/CryptoAgent：面向密码学的智能体 /mnt/hgfs/crypto-agent -o allow_other
ls /mnt/hgfs/crypto-agent/scripts/setup_dify.sh  # 验证
```

### 方式 B：直接复制脚本内容

```bash
# 在虚拟机终端里:
nano ~/setup_dify.sh
# 把 setup_dify.sh 的内容粘贴进去，Ctrl+X 保存

# 或者用 cat 创建:
cat > ~/setup_dify.sh << 'ENDOFSCRIPT'
# (粘贴 setup_dify.sh 的全部内容)
ENDOFSCRIPT
```

### 方式 C：虚拟机内直接下载（如果有网络）

```bash
# 如果虚拟机能联网:
wget https://raw.githubusercontent.com/langgenius/dify/main/docker/docker-compose.yaml
# 然后手动执行下面第三步的命令
```

## 第三步：运行部署脚本

```bash
cd ~
chmod +x setup_dify.sh
bash setup_dify.sh
```

首次运行会：
- 安装 Docker（如未装）
- 配置国内镜像加速
- 克隆 Dify 源码
- 拉取镜像并启动（约 5-10 分钟）

## 第四步：访问 Dify

```bash
# 查看虚拟机 IP
ip addr show | grep 'inet ' | grep -v 127.0.0.1

# 假设输出: inet 192.168.xxx.xxx
# 在 Windows 浏览器打开: http://192.168.xxx.xxx
```

首次访问会自动跳到 `/install` 初始化页面：
1. 设置管理员邮箱和密码
2. 配置模型提供商（填入 DeepSeek API Key）
3. 进入 Dify 主界面

## 第五步：导入密码学 Agent

```
1. Dify 首页 → 「创建应用」→ 选择「Agent」
2. 应用设置 → 「导入 DSL」
3. 上传这个文件:
   crypto-scholar-agent/dify/crypto-scholar-workflow.yml

4. Agent 设置 → 系统提示词 → 粘贴:
   crypto-scholar-agent/dify/system_prompt.py 的内容

5. 保存 & 发布
```

## 第六步：创建知识库并上传语料

### 方式 A：通过 Dify Web UI 手动上传

```
1. Dify 顶部 → 「知识库」→ 创建知识库
2. 上传 crypto-scholar-agent/corpus/processed/ 下的 .md 文件
```

### 方式 B：通过 Python API 自动上传

```bash
# 在 Windows 上运行（需要先配置好 .env 中的 DIFY_API_KEY）
cd F:\Codex\CryptoAgent：面向密码学的智能体
python -c "
from src.dify_client import DifyClient, bootstrap_datasets
from src.config import PROCESSED_DIR

client = DifyClient(
    base_url='http://<虚拟机IP>/v1',  # 替换为实际 IP
    api_key='app-xxxxxxxx'           # 在 Dify 设置中获取
)
datasets = bootstrap_datasets(client, PROCESSED_DIR)
print(datasets)
"
```

## 第七步：测试对话

在 Dify 预览面板或通过 API 测试：

```bash
python -c "
from src.dify_client import DifyClient
client = DifyClient(
    base_url='http://<虚拟机IP>/v1',
    api_key='app-xxxxxxxx'
)
resp = client.chat_message('AES-256 和 SM4 的安全性对比？')
print(resp['answer'])
"
```

## 常见问题

### Q: 虚拟机 IP 变了怎么办？
```bash
# 在 VMware 网络设置中改为「桥接模式」，IP 更稳定
# 或者设置静态 IP
```

### Q: Docker 拉取镜像慢？
```bash
# 脚本已配置了国内镜像加速，如果还慢：
sudo tee /etc/docker/daemon.json <<'EOF'
{
  "registry-mirrors": [
    "https://docker.1ms.run",
    "https://docker.xuanyuan.me",
    "https://hub.rat.dev"
  ]
}
EOF
sudo systemctl restart docker
```

### Q: 如何停止 Dify？
```bash
cd ~/dify/docker
sudo docker compose down     # 停止
sudo docker compose up -d    # 重新启动
```
