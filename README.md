好的，以下是根据你们实验报告（基于 Online Boutique 和豆包 API）调整后的完整 `README.md` 文档。你可以直接替换原仓库中的 README 文件。

---

# LasRCA – 适配 Online Boutique 的 One-Shot 故障根因分析框架

> 本项目基于 [AmanecerTrio/LasRCA](https://github.com/AmanecerTrio/LasRCA) 进行复现与定制，用于《软件测试与维护》大作业（第34小组）。  
> **主要改动**：将 LLM 后端从 GPT-4 切换为**豆包 (Doubao) API**，数据来源从 CCF 竞赛数据集替换为 **Online Boutique 微服务系统**（经 Prometheus 采集 + Chaos Mesh 注入故障）。

---

## 📌 项目简介

LasRCA 是一种面向云原生系统的单样本（one-shot）根因分析框架，通过**小型分类器与大语言模型协作**，在标注样本极少的情况下实现故障类型识别与根因定位。

本实验将其部署在 **Online Boutique** 微服务集群上，利用 Chaos Mesh 注入 CPU 压力、内存压力、Pod Kill、网络延迟等故障，采集日志、KPI 指标（CPU、内存、网络等）和调用链数据，验证 LasRCA 在服务级与节点级故障定位上的效果。

---

## 📦 依赖与环境

### 运行环境
- **Kubernetes 集群**：Minikube（或任意 K8s 环境）
- **监控**：Prometheus + Grafana（采集指标）
- **混沌工程**：Chaos Mesh（注入故障）
- **Python 版本**：3.10（推荐使用 `pytorch/pytorch:2.0.1-cuda11.7-cudnn8-devel` 镜像）
- **硬件**：测试使用 Intel Gold 6226R + 128GB RAM + RTX 4090（GPU 非必需，但可加速 TS2Vec 预训练）

### Python 依赖
```bash
cd ./code
pip install -r requirements.txt
```

---

## 📁 项目结构（本实验使用）

```
.
├── README.md                          # 本说明文件
├── code/
│   ├── data_filter/                   # 数据预处理（本实验未使用 CCF 原始数据，保留框架）
│   ├── llm/
│   │   └── common.py                  # ★ 已修改：豆包 API 配置（关键）
│   ├── pretrain/                      # TS2Vec 预训练（可选）
│   ├── shared_util/                   # 工具函数
│   ├── tasks/
│   │   ├── models/                    # 小分类器组件
│   │   ├── base.py                    # RCA 基类
│   │   ├── dataset.py                 # 加载本地特征数据
│   │   ├── eval.py                    # 评估指标
│   │   └── las_rca.py                 # ★ 主实验脚本（已调整路径与模型名）
│   ├── pretrain.sh
│   ├── reproduce.sh                   # （本实验未使用）
│   └── requirements.txt
├── model/                             # 预训练模型参数（从原项目链接下载，或自行训练）
└── temp_data/                         # ★ 本实验生成的本地特征数据（从 Online Boutique 采集）
    └── A/
        ├── selected_samples/          # 单样本标注文件 (selected_samples_k_0.pkl)
        ├── llm/                       # LLM 提示词与响应缓存
        └── ...（其他中间文件）
```

> **注意**：`temp_data/` 目录由你们的数据预处理脚本生成，非从原项目下载。

---

## 🔧 关键修改说明

### 1. LLM 后端替换为豆包 (Doubao)
- **修改文件**：`code/llm/common.py`
- **具体改动**：
  ```python
  # 原配置（GPT-4）
  # client = OpenAI(api_key="your-gpt-key")
  
  # 新配置（豆包）
  DOUBAO_API_KEY = "your-doubao-api-key"          # 替换为真实 Key
  DOUBAO_BASE_URL = "https://api.doubao.com/v1"
  DOUBAO_MODEL = "doubao-pro-32k"                 # 根据实际开通模型调整
  
  client = OpenAI(api_key=DOUBAO_API_KEY, base_url=DOUBAO_BASE_URL)
  ```
- **模型名称**：在 `generate_gpt_query()` 函数中，将 `"model"` 字段改为 `DOUBAO_MODEL`。

### 2. 数据路径适配
- 原始代码使用硬编码路径 `/workspace/project/working/2024/LasRCA/temp_data/`。
- 本实验将采集的特征文件按相同结构放置，或修改 `common.py` 中的 `base_path` 变量指向实际目录。

### 3. 特征构建
- 从 Prometheus 导出 KPI 数据（CPU、内存、网络等），按 **10 秒时间桶**聚合，计算均值、方差、最大值等统计量。
- 结合日志模板向量和调用链特征，构造 `selected_samples.pkl`（每类故障仅 1 个标注样本）、未标注样本池和测试集。

---

## 🚀 运行步骤（完整复现流程）

### 前置条件
- Online Boutique 已部署并运行在 Kubernetes 集群中。
- Prometheus 已配置抓取所有业务 Pod 的指标。
- Chaos Mesh 已安装，可注入故障。
- 豆包 API Key 已获取并填入 `common.py`。

### 步骤 1：准备数据
运行数据采集与预处理脚本（由小组自行编写），生成 `temp_data/A/` 下的特征文件，确保包含：
- `selected_samples/selected_samples_k_0.pkl`
- 其他必要的中间文件（如 `ent_edge_index_generator` 等，本实验已按原项目接口生成）。

### 步骤 2：初始训练（无 LLM 辅助，k=0）
1. 编辑 `code/tasks/las_rca.py`：
   - 第 211 行：设置 `k = 0`
   - 取消注释 267-268 行，注释 275-297 行（使用普通训练模式）。
2. 运行：
   ```bash
   cd ./code
   python ./tasks/las_rca.py
   ```
3. 记录初始分类器性能（作为基线）。

### 步骤 3：LLM 故障标签生成（迭代 1）
1. 确保 `code/llm/common.py` 中的 `k` 保持为 `0`（仅一轮标注）。
2. 依次执行：
   ```bash
   python ./llm/first_stage.py
   python ./llm/second_stage.py
   python ./llm/third_stage.py
   python ./llm/summarization_stage.py
   python ./llm/update_dataset.py
   ```
   > 这些脚本会调用豆包 API 对高混淆样本生成伪标签，并更新数据集。

### 步骤 4：小分类器重训练（融合 LLM 标签，k=1）
1. 修改 `las_rca.py`：
   - 第 211 行：`k = 1`
   - 第 212 行：`model_name = "doubao-pro-32k"`（与 `common.py` 一致）
   - 取消注释 267-270 行，注释 275-297 行（使用 LLM 增强训练模式）。
2. 再次运行：
   ```bash
   python ./tasks/las_rca.py
   ```
3. 查看输出评估指标（AC@1/3/5、故障分类准确率等）。

---

## 📊 实验结果摘要（本实验数据）

| 任务 | 指标 | 结果 |
|------|------|------|
| 服务级故障定位 | AC@1 / AC@3 / AC@5 | 较高，有效缩小可疑根因范围 |
| 故障类型分类（服务级） | 准确率 | 较高 |
| 故障类型分类（节点级） | 准确率 | 偏低（样本稀疏，特征区分度不足） |

> 详细分析与图表参见小组实验报告第五章第 6 节。

---

## ⚠️ 重要注意事项

- **API 费用**：豆包为付费服务，请确保账户余额充足，并合理设置 `max_tokens` 避免过度消耗。
- **路径配置**：若代码使用绝对路径，请统一修改或建立软链接，避免 `FileNotFoundError`。
- **模型名称**：火山引擎方舟的模型 ID 可能包含后缀（如 `-32k`），务必与控制台显示完全一致。
- **网络**：运行环境需能访问 `api.doubao.com`（国内通常无需代理）。
- **随机种子**：为保证可复现，在 `las_rca.py` 第 210 行附近设置了固定种子（405-409），建议保持。

---

## 📎 相关资源

- 原项目仓库：[AmanecerTrio/LasRCA](https://github.com/AmanecerTrio/LasRCA)
- 豆包 API 文档：[火山引擎方舟](https://www.volcengine.com/product/ark)
- 本实验开源仓库（AIOps Agent）：[https://github.com/guyi-a/aiopsagent](https://github.com/guyi-a/aiopsagent)
- 小组完整实验报告（PDF）见提交材料。

---

**修改日期**：2026年6月  
**维护者**：第34小组（徐佳伟 等）