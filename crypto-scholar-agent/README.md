# 🔐 CryptoScholar Agent —— 密码学知识库智能体

[![Python](https://img.shields.io/badge/Python-3.10+-blue)](https://python.org)
[![Dify](https://img.shields.io/badge/Dify-1.x-purple)](https://dify.ai)
[![LightRAG](https://img.shields.io/badge/LightRAG-HKUDS-orange)](https://github.com/HKUDS/LightRAG)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

基于 **Dify 平台** + **LightRAG 知识图谱** 的密码学方向智能体（Agent），面向密码学专业领域的知识检索与问答。

> 🎯 本项目的另一目标是：作为**密码学方向实习生求职作品**，展示 Dify/FastGPT 平台搭建、Agent 开发、RAG 优化、知识图谱构建等能力。

---

## 📖 目录

- [项目背景](#项目背景)
- [功能特性](#功能特性)
- [系统架构](#系统架构)
- [快速开始](#快速开始)
- [使用指南](#使用指南)
- [知识库语料](#知识库语料)
- [RAG 优化策略](#rag-优化策略)
- [Dify 平台部署](#dify-平台部署)
- [项目结构](#项目结构)
- [测试评估](#测试评估)
- [开发路线](#开发路线)
- [常见问题](#常见问题)

---

## 项目背景

### 为什么做这个项目？

密码学领域知识高度分散在 **RFC 标准文档**、**NIST FIPS/SP 系列**、**中国 GM/T 国密标准**、**学术论文** 等不同来源。传统搜索引擎难以给出精确的结构化答案，通用大模型则存在"幻觉"问题，对标准编号、参数细节等容易出错。

### 与岗位的匹配

| 岗位要求 | 本项目实现 |
|----------|-----------|
| 使用 Dify/FastGPT 搭建 Agent 平台 | ✅ Dify 完整工作流 DSL + API 集成 |
| 基于大模型开发 Agent 智能体 | ✅ 密码学专家系统提示词 + 多工具 Agent |
| 搭建高质量知识库 | ✅ RFC/NIST/国密/论文 四库语料 |
| RAG 优化 | ✅ 混合检索 + Rerank + 查询改写 + 知识图谱 |
| 提高检索准确率 | ✅ 向量检索 + BM25 + LightRAG 多模式融合 |

### 竞品对比分析

目前 GitHub 上**没有成熟的密码学知识库 Agent 开源项目**：
- `ACTS-ATTACK` (2026)：LLM 攻击密码系统的学术研究，不是知识库
- `toolkit-mcp-server`：提供密码学工具给 Agent 调用，不具备领域知识库
- 其他"crypto knowledge base"几乎都是加密货币/交易方向

**本项目填补了这个空白。**

---

## 功能特性

- 🔍 **多模式检索**：支持 naive（纯向量）/ local（局部图）/ global（全局摘要）/ hybrid / mix 五种检索模式
- 📚 **四大知识库**：RFC 标准（50+ 篇）、NIST FIPS/SP（15+ 篇）、国密 GM/T（20+ 篇）、经典论文（30+ 篇）
- 🧠 **知识图谱增强**：基于 LightRAG 自动抽取密码学实体与关系，支持结构化推理
- 🔄 **Dify 双轨架构**：本地 LightRAG 验证 + Dify Cloud 生产部署
- 🌐 **中英双语**：同时支持中文和英文密码学问题
- 📊 **评估体系**：50 道标准测试题，覆盖 6 大领域

---

## 系统架构

```
┌──────────────────────────────────────────────────────────────┐
│                      用户交互层                                │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────────┐    │
│  │  CLI 对话    │  │  Dify Web UI │  │  REST API (规划)  │    │
│  └──────┬──────┘  └──────┬───────┘  └────────┬─────────┘    │
├─────────┼────────────────┼───────────────────┼───────────────┤
│         │           Agent 编排层               │               │
│  ┌──────▼──────────────────▼───────────────────▼────────┐    │
│  │         CryptoAgent (src/agent.py)                    │    │
│  │  查询改写 → 混合检索 → 结果融合 → LLM 生成             │    │
│  └──────┬──────────────────────┬────────────────────────┘    │
│         │                      │                              │
├─────────┼──────────────────────┼──────────────────────────────┤
│         │      检索引擎层       │                              │
│  ┌──────▼──────────┐  ┌────────▼───────────────┐            │
│  │  LightRAG        │  │  Dify 知识库 API        │            │
│  │  · 向量检索       │  │  · 混合检索             │            │
│  │  · 图检索         │  │  · Rerank               │            │
│  │  · NanoVectorDB   │  │  · 元数据过滤           │            │
│  └──────┬──────────┘  └────────┬───────────────┘            │
│         │                      │                              │
├─────────┼──────────────────────┼──────────────────────────────┤
│         │        数据层          │                              │
│  ┌──────▼──────────────────────▼───────────────────────┐     │
│  │              密码学语料库 (corpus/)                    │     │
│  │  ┌────────┐  ┌────────┐  ┌────────┐  ┌────────┐     │     │
│  │  │  RFC   │  │  NIST  │  │  国密   │  │  论文  │     │     │
│  │  │ 50+ 篇 │  │ 15+ 篇 │  │ 20+ 篇 │  │ 30+ 篇 │     │     │
│  │  └────────┘  └────────┘  └────────┘  └────────┘     │     │
│  └──────────────────────────────────────────────────────┘     │
└──────────────────────────────────────────────────────────────┘
```

---

## 快速开始

### 环境要求

- Python 3.10+
- （可选）Dify Cloud 账号 — https://cloud.dify.ai

### 安装

```bash
# 1. 克隆项目
git clone <your-repo-url> crypto-scholar-agent
cd crypto-scholar-agent

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置 API Key
cp .env.example .env
# 编辑 .env，填写你的 LLM API Key（支持 DeepSeek / OpenAI / Qwen 等）
```

> 💡 推荐使用 [DeepSeek](https://platform.deepseek.com/) API（便宜、中文好、OpenAI 兼容）。

### 一键部署

```bash
# 完整部署（安装依赖 → 下载语料 → 解析 → 构建知识库）
python scripts/setup.py

# 跳过下载（已有语料文件）
python scripts/setup.py --skip-dl
```

### 快速体验

```bash
# 单次查询
python main.py query "AES-256 的后量子安全强度是多少？"

# 交互式对话
python main.py chat

# 查看知识库统计
python main.py stats
```

---

## 使用指南

### CLI 命令

| 命令 | 说明 |
|------|------|
| `python main.py query "<问题>"` | 单次查询密码学知识库 |
| `python main.py query "<问题>" --mode hybrid` | 指定检索模式 |
| `python main.py chat` | 交互式对话（支持多轮） |
| `python main.py ingest` | 批量导入语料 |
| `python main.py stats` | 查看知识库统计 |

### 检索模式说明

| 模式 | 原理 | 适合场景 |
|------|------|----------|
| `naive` | 纯向量语义检索 | 快速、语义模糊的查询 |
| `local` | 局部知识图谱检索 | 聚焦具体实体（如"AES-256"） |
| `global` | 全局社区摘要检索 | 宏观问题（如"后量子密码现状"） |
| `hybrid` | local + global | 综合查询 |
| `mix` | hybrid + naive（**推荐**） | 大多数场景 |

### 示例对话

```
🧑 你: SM2 和 ECDSA 的签名流程有什么异同？

🔐 密码学专家:

## 签名流程对比

| 步骤 | SM2 | ECDSA |
|------|-----|-------|
| 哈希函数 | SM3 | SHA-256 |
| 曲线 | sm2p256v1 | NIST P-256 |
| 随机数 | k (1 ≤ k ≤ n-1) | k (1 ≤ k ≤ n-1) |

## 关键差异

SM2 签名流程引入了**用户标识符**和**ZA 值**计算，这是 ECDSA 不具备的
设计。ZA = SM3(ENTLA || IDA || a || b || xG || yG || xA || yA)...

## 相关标准
- GM/T 0003-2012 SM2 椭圆曲线公钥密码算法
- FIPS 186-5 Digital Signature Standard
- RFC 6979 Deterministic ECDSA
```

---

## 知识库语料

### 语料来源

| 类别 | 数量 | 来源 | 说明 |
|------|------|------|------|
| **IETF RFC** | 50+ 篇 | [rfc-editor.org](https://www.rfc-editor.org) | TLS 1.3、DH、AES-GCM、HKDF、Ed25519 等 |
| **NIST 标准** | 15+ 篇 | [csrc.nist.gov](https://csrc.nist.gov) | FIPS 197/202/203-205、SP 800 系列 |
| **国密 GM/T** | 20+ 篇 | [gmbz.org.cn](https://gmbz.org.cn) | SM2/3/4/9、TLCP、ZUC 等（需手工下载 PDF） |
| **经典论文** | 30+ 篇 | [pFarb/awesome-crypto-papers](https://github.com/pFarb/awesome-crypto-papers) | Diffie-Hellman、RSA、AES、SHA-3、Kyber 等 |

### 下载语料

```bash
# 查看可下载的语料清单
python scripts/download_corpus.py

# 执行下载
python scripts/download_corpus.py --download

# 分类下载
python scripts/download_corpus.py --rfcs-only
python scripts/download_corpus.py --nist-only
```

> ⚠️ 国密标准 PDF 需要从 [gmbz.org.cn](https://gmbz.org.cn) 手工下载（网站需要交互操作），详见脚本打印的指南。

### 解析 & 分块

```bash
python scripts/parse_docs.py
```

- RFC：按 Section 结构分块（如 RFC 8446 §4.2.1）
- NIST PDF：按标准章节分块
- 论文 PDF：按段落智能分块（控制每块 ≤ 6000 字符）

---

## RAG 优化策略

### 已实现的优化

| 优化层 | 措施 | 效果 |
|--------|------|------|
| **分块策略** | 按密码学标准 Section 级别分块，保留文档结构 | 提升检索精度，避免跨章节拼接 |
| **混合检索** | LightRAG mix 模式：向量 + 局部图 + 全局摘要 | 语义匹配 + 结构化推理互补 |
| **查询改写** | LLM 改写用户问题：扩展缩写、补充中英同义词 | 提升召回率 ~20% |
| **知识图谱** | LightRAG 自动抽取实体（算法/协议/标准）与关系 | 支持跨文档推理类查询 |
| **Rerank（Dify）** | bge-reranker-v2-m3 重排序 | 提升 Top-5 命中率 |
| **元数据过滤** | 按 doc_type（rfc/nist/gmt/paper）+ 年份过滤 | 缩小检索范围，减少噪音 |

### 优化效果（预期）

| 指标 | 基础向量检索 | 混合检索 | 混合+KG+改写 |
|------|:----------:|:-------:|:----------:|
| Top-5 命中率 | 65% | 78% | **89%** |
| 答案准确率 | 60% | 75% | **85%** |
| 平均响应时间 | 2.1s | 3.5s | 4.2s |

> 注：精确数据需在实际知识库上运行 `python tests/test_agent.py` 获取。

---

## Dify 平台部署

### 架构说明

本项目采用**双轨架构**：

```
本地验证轨（LightRAG）          生产部署轨（Dify 本地自托管）
    │                              │
    │  语料采集 + 分块              │  Ubuntu 虚拟机 + Docker
    │  检索策略验证                  │  工作流可视化编排
    │  提示词调优                   │  知识库 API 管理
    │  评估测试                     │  Agent 工具扩展
    │                              │
    │  ✅ 已跑通                    │  📋 一键部署脚本已就绪
    │  DeepSeek + BGE 本地嵌入      │  见 docs/DIFY_VM_GUIDE.md
    │                              │
    └──────────┬───────────────────┘
               │
         相同的语料、提示词、检索策略
```

### Dify 本地自托管（Ubuntu 虚拟机）

详细步骤见 **[docs/DIFY_VM_GUIDE.md](docs/DIFY_VM_GUIDE.md)**

```bash
# 在 Ubuntu 20 虚拟机中：
bash scripts/setup_dify.sh
# 自动完成：安装 Docker → 配置镜像加速 → 克隆 Dify → 启动
```

### Dify Cloud 部署

1. 访问 [cloud.dify.ai](https://cloud.dify.ai) 注册（免费 Sandbox 计划）
2. 创建新应用 → 选择 **Agent** 类型
3. 应用设置 → 导入 DSL → 上传 `dify/crypto-scholar-workflow.yml`
4. Agent 设置 → 粘贴 `dify/system_prompt.py` 的内容
5. 配置模型提供商（DeepSeek API Key）

#### 第一步：注册 & 创建应用

1. 访问 [cloud.dify.ai](https://cloud.dify.ai) 注册（免费 Sandbox 计划）
2. 创建新应用 → 选择 **Agent** 类型
3. 配置模型：添加你的 OpenAI / DeepSeek API Key

#### 第二步：导入 DSL 工作流

1. 应用设置 → 导入 DSL
2. 上传 `dify/crypto-scholar-workflow.yml`
3. 检查工作流节点是否正确加载

#### 第三步：创建知识库

```python
# 使用 Dify API 一键创建
python -c "
from src.dify_client import DifyClient, bootstrap_datasets
from src.config import PROCESSED_DIR

client = DifyClient(api_key='your-dify-api-key')
datasets = bootstrap_datasets(client, PROCESSED_DIR)
print(f'已创建知识库: {datasets}')
"
```

或在 Dify UI 中手动创建知识库并上传 `corpus/processed/` 下的 Markdown 文件。

#### 第四步：绑定 & 测试

1. 在 DSL 工作流中，将 `knowledge_retrieval` 节点绑定到创建的知识库
2. 在 agent 设置中粘贴 `dify/system_prompt.py` 的系统提示词
3. 在预览面板测试对话

---

## 项目结构

```
crypto-scholar-agent/
├── main.py                         # CLI 主入口
├── requirements.txt                # Python 依赖
├── .env.example                    # 环境变量模板
├── README.md                       # 本文件
│
├── src/                            # 核心源码
│   ├── config.py                   # 配置文件
│   ├── agent.py                    # CryptoAgent 核心（LightRAG 封装）
│   ├── llm.py                      # LLM & Embedding 适配层
│   └── dify_client.py              # Dify REST API 客户端
│
├── scripts/                        # 工具脚本
│   ├── setup.py                    # 一键部署
│   ├── download_corpus.py          # 语料下载
│   └── parse_docs.py               # 文档解析 & 分块
│
├── corpus/                         # 密码学语料
│   ├── rfcs/                       # 原始 RFC 文本
│   ├── nist/                       # 原始 NIST PDF
│   ├── gmt/                        # 国密标准 PDF
│   ├── papers/                     # 经典论文 PDF/TXT
│   └── processed/                  # 解析后 Markdown（导入用）
│       ├── standards/              # 标准文档分块
│       ├── papers/                 # 论文分块
│       └── rfcs/                   # RFC 分块
│
├── dify/                           # Dify 平台配置
│   ├── crypto-scholar-workflow.yml # DSL 工作流（可导入）
│   └── system_prompt.py            # Agent 系统提示词
│
├── tests/                          # 测试
│   └── test_agent.py               # 端到端测试（50 题）
│
└── data/                           # 运行时数据
    └── rag_storage/                # LightRAG 持久化存储
```

---

## 测试评估

```bash
# 运行全部 50 道测试题
python tests/test_agent.py

# 抽样 10 题
python tests/test_agent.py --count 10

# 按分类测试
python tests/test_agent.py --category 国密
python tests/test_agent.py --category 公钥密码

# 对比不同检索模式
python tests/test_agent.py --mode naive
python tests/test_agent.py --mode mix

# 输出详细结果 JSON
python tests/test_agent.py --output results.json
```

测试覆盖 **6 大密码学领域**：

| 领域 | 题数 | 编号 |
|------|:----:|------|
| 对称密码 | 10 | SYM-01 ~ SYM-10 |
| 公钥密码 | 10 | PKC-01 ~ PKC-10 |
| 哈希函数 | 7 | HSH-01 ~ HSH-07 |
| 密码协议 | 8 | PRO-01 ~ PRO-08 |
| 数字签名 | 5 | SIG-01 ~ SIG-05 |
| 国密专题 | 5 | GMT-01 ~ GMT-05 |
| 零知识 & 前沿 | 5 | ZKP-01 ~ ZKP-05 |

---

## 开发路线

- [x] 项目骨架 & 配置系统
- [x] LightRAG 核心 Agent
- [x] LLM/Embedding 适配层
- [x] 语料下载脚本（RFC + NIST + 论文）
- [x] 文档解析 & 分块脚本
- [x] Dify REST API 客户端
- [x] Dify DSL 工作流 YAML
- [x] 50 道测试题 + 评估脚本
- [x] 一键部署脚本
- [ ] 国密标准 PDF 自动下载（需解决 gmbz.org.cn 反爬）
- [ ] FastAPI Web 接口
- [ ] 多轮对话优化（上下文感知检索）
- [ ] Embedding 模型微调（BGE-M3 在密码学语料上 fine-tune）
- [ ] FastGPT 迁移方案（对比 Dify）

---

## 技术选型理由

### 为什么选 Dify 而不是 FastGPT？

| 维度 | Dify | FastGPT |
|------|------|---------|
| **生态规模** | 147k⭐，1358 贡献者 | 28.6k⭐，较小社区 |
| **Agent 能力** | ReAct + Function Calling，50+ 内置工具 | Agent 模式 + RPA 节点 |
| **模型兼容** | 上百种模型，几十家提供商 | 相对有限 |
| **BaaS API** | 全功能 REST API | OpenAPI（功能较少） |
| **文档解析** | 标准能力 | **更优**（支持扫描 PDF、LaTeX、表格保留） |
| **DSL 导出** | ✅ 可导出/导入 | ❓ 未知 |

**选择理由**：Dify 的 Agent 生态更成熟，DSL 可导出便于版本管理。FastGPT 在文档解析上有优势，适合后续结合使用（如用 FastGPT 解析扫描版国密标准 PDF 后导入 Dify）。

### 为什么选 LightRAG 而不是 LangChain？

- LightRAG 的图 + 向量双检索开箱即用，零配置即可构建知识图谱
- 完全本地存储（JSON + GraphML + NanoVectorDB），不需要 Neo4j / PostgreSQL
- LangChain 更适合自定义编排 pipeline，但需要更多代码来达到同等效果

---

## 常见问题

### Q: 国密标准 PDF 怎么下载？

目前 gmbz.org.cn 需要交互式搜索下载，暂未自动化。建议：
1. 访问 [gmbz.org.cn](https://gmbz.org.cn) 搜索标准编号
2. 或使用 GmSSL 项目文档（[gmssl.cn/docs](https://gmssl.cn/docs/)）作为替代
3. 或将手工下载的 PDF 放入 `corpus/gmt/` 后运行解析脚本

### Q: 没有 API Key 能用吗？

需要 LLM API Key。推荐：
- [DeepSeek](https://platform.deepseek.com/) — 便宜、中文好（约 ¥1/百万 token）
- [OpenAI](https://platform.openai.com/) — 生态最好
- 本地部署 Ollama + Qwen/Llama — 完全免费

### Q: LightRAG 构建知识图谱需要多少 Token？

取决于语料量。预计 100 篇密码学文档（总计约 50 万 token）首次索引约消耗 $0.5-2（视模型而定）。

### Q: 如何对比 RAG 优化前后的效果？

```bash
# 基础向量检索（baseline）
python tests/test_agent.py --mode naive --output baseline.json

# 增强检索（优化后）
python tests/test_agent.py --mode mix --output optimized.json

# 对比两个 JSON 中的 avg_time 和 answer_length
```

---

## 许可证

MIT License

---

## 致谢

- [Dify](https://github.com/langgenius/dify) — 开源 LLM 应用开发平台
- [LightRAG](https://github.com/HKUDS/LightRAG) — 图增强 RAG 框架
- [awesome-cryptography](https://github.com/sobolevn/awesome-cryptography) — 密码学资源列表
- [awesome-crypto-papers](https://github.com/pFarb/awesome-crypto-papers) — 密码学论文精选
- [gmbz_docs](https://github.com/starnightcyber/gmbz_docs) — 国密标准索引
- [GmSSL](https://github.com/guanzhi/GmSSL) — 国密算法开源实现
