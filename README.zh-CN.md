<p align="center">
  <img src="docs/assets/readme-hero.svg" alt="Smart Maintenance | AI4I 2020 · Machine Learning · IoT" width="960" />
</p>

<p align="center">
  <a href="README.md"><kbd>English</kbd></a> &nbsp; <a href="README.de.md"><kbd>Deutsch</kbd></a> &nbsp; <a href="README.zh-CN.md"><kbd><strong>中文</strong></kbd></a>
</p>

<p align="center">
  <strong>将机器故障分类与互联的智能维护仪表盘结合。</strong><br />
  Haocheng Feng &amp; Luca Siewecke · Hochschule Bielefeld · Smart Services und -Devices
</p>

<p align="center">
  <a href="https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/demo-runbook.md"><strong>▶ 现场演示手册</strong></a> &nbsp;·&nbsp; <a href="https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/integration-validation.md">验收测试</a> &nbsp;·&nbsp; <a href="https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/ml-phase2-results.md">模型报告</a> &nbsp;·&nbsp; <a href="https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/actions/workflows/ml-checks.yml?query=branch%3Aintegration%2Fml-iot">GitHub Actions</a>
</p>

<p align="center">
  <kbd>Python 3.11.11</kbd> &nbsp; <kbd>scikit-learn</kbd> &nbsp; <kbd>FastAPI</kbd> &nbsp; <kbd>MQTT</kbd> &nbsp; <kbd>Node-RED</kbd> &nbsp; <kbd>ThingsBoard</kbd>
</p>

> [!IMPORTANT]
> **正式展示分支：** [`integration/ml-iot`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/integration/ml-iot)（2026 年 12 月 14 日）。`main` 保留原始项目框架；请使用联调分支运行完整原型。

## 项目概览

Smart Maintenance 是两人合作的课程项目。系统回放 AI4I 2020 的合成机器记录，通过训练完成的分类器识别当前记录中的故障，并将预测状态与传感器数据传输至 IoT 仪表盘。

- **机器学习：** 已执行的 EDA、防止数据泄漏的预处理、特征工程、随机森林与 Logistic Regression 对比、模型管线保存与 FastAPI 推理。
- **物联网：** Python CSV 回放、Mosquitto MQTT、Node-RED 流程与 ThingsBoard 传感器/风险仪表盘。
- **异常处理：** 明确处理无效输入、服务故障、重复消息及过期数据；不会将预测失败误报为低风险。

## 系统架构

<p align="center">
  <img src="docs/assets/architecture.svg" alt="AI4I CSV replay → Mosquitto MQTT → Node-RED → FastAPI model → Node-RED → ThingsBoard" width="960" />
</p>

双方通过 v1 JSON 契约对接，包含六项模型输入以及设备和发送时间元数据；传感器单位为 Kelvin、rpm、Nm 和 min。Node-RED 将请求发送给 FastAPI，再把响应映射到 ThingsBoard 遥测数据。独立 ML 演示无需 MQTT 环境。

[传感器契约](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/data-contract.md) · [API 集成指南](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/api-integration.md) · [IoT 启动指南](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/iot/README.md)

## 模型表现

**10,000 条记录 · 339 条故障（3.39%）· 60/20/20 分层划分（随机种子 42）。** 最终选用的未加权随机森林使用六项基础输入，并派生温差与机械功率。决策阈值 **0.23906** 仅通过验证集选定，未使用独立测试集优化。

<p align="center">
  <img src="docs/assets/model-evaluation.svg" alt="Held-out 2000 records: F1 82.96%, precision 83.58%, recall 82.35%, average precision 0.8821; confusion matrix TN 1921, FP 11, FN 12, TP 56." width="960" />
</p>

**独立测试集（n = 2,000）：** 精确率 **83.58%** · 召回率 **82.35%** · F1 **82.96%** · 平均精确率（AP） **0.8821**。实际 68 条故障中检出 56 条、漏报 12 条，另有 11 条误报。

**[查看完整实验、混淆矩阵及适用范围 →](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/ml-phase2-results.md)**

**Notebook：** [EDA 数据探索](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/ml/notebooks/EDA.ipynb) · [数据预处理](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/ml/notebooks/02_preprocessing.ipynb) · [模型训练](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/ml/notebooks/03_model_training.ipynb)

## 现场演示场景

<p align="center">
  <img src="docs/assets/dashboard-preview.png" alt="真实 ThingsBoard 仪表盘截图：预测状态 ok、高风险、模型警告及扭矩、工具磨损和温度回放图表" width="960" /><br />
  <sub>2026 年 12 月 9 日真实运行的本地 ThingsBoard 仪表盘 · 高风险 CSV 回放（位置 50） · 合成独立记录的演示截图节选。</sub>
</p>

以下场景均在本地最终验收中观察到。示例模型分数是未经校准的分类器输出，不是真实工业场景的故障概率。

| 场景 | 预测状态 / 风险等级 | 实际表现 |
| --- | --- | --- |
| CSV 位置 0 | `ok` / `low` | 分数 0；传感器数据更新 |
| CSV 位置 50 | `ok` / `high` | 分数 0.95736；显示模型警告 |
| 负扭矩（故意无效） | `unavailable` / `unavailable` | HTTP 422；无效测量值未存储 |
| ≥15 秒未接收新样本 | `stale` / `stale` | 仅更新状态；原测量时间戳不变 |
| 恢复后发送新记录 | `ok` / `high` | 恢复当前模型预测 |

## 本地运行

克隆已经验证的联调分支（而非初始框架）：

```sh
git clone --branch integration/ml-iot https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance.git
cd SMSD_Smart_Maintenance
```

现场演示手册包含 Docker 配置、ThingsBoard 设备绑定、Node-RED 流程及仪表盘导入步骤。独立 ML 演示也可不使用 Docker 运行。

**[现场演示手册 →](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/demo-runbook.md)**

联调分支 README 提供可执行的依赖安装与推理命令。演示手册还包含完整启动流程、彩排、备用演示和关闭指引。

**[打开联调分支 README →](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/README.zh-CN.md)**

## 仓库导航

| 模块 | 路径 | 内容 |
| --- | --- | --- |
| 数据科学 | [`ml/notebooks`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/integration/ml-iot/ml/notebooks) | 已执行的 EDA、预处理、训练 Notebook |
| 模型与 API | [`ml/README.md`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/ml/README.md) | 实验复现、模型管线及预测服务 |
| IoT | [`iot/README.md`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/iot/README.md) | MQTT 回放、固定 Docker 镜像、Node-RED 与 ThingsBoard |
| 测试 | [`tests`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/integration/ml-iot/tests) | 数据集、模拟器、模型、契约及 API 检查 |
| 文档 | [`docs`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/integration/ml-iot/docs) | 架构、验收、需求与展示指南 |
| 数据溯源 | [`docs/data-provenance.md`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/data-provenance.md) | 数据来源、SHA-256 和原始许可 |

## 团队与分工

| 负责人 | 主要贡献 |
| --- | --- |
| Haocheng Feng | EDA、预处理、特征工程、机器学习与 FastAPI |
| Luca Siewecke | 传感器回放、MQTT、Node-RED 和 ThingsBoard 仪表盘 |
| 双方 | 联调、测试、文档与现场展示 |

开发分支：[`feature/ml`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/feature/ml) · [`feature/iot`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/feature/iot) · [`integration/ml-iot`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/integration/ml-iot)。接口契约的变动由双方共同审查。

## 验证结果与边界

**2026 年 12 月 9 日 — 本地 Apple Silicon Mac 实测。** 全链路还验证了不合法 JSON、重复消息、API 停止与约 5 秒请求超时、MQTT 断线和恢复；使用全新 Docker 数据卷、新设备及新建锁定版本 Python 环境也成功跑通。

| 检查项 | 结果 |
| --- | --- |
| Python 测试（含真实模型） | **51 项通过** |
| Node-RED 流程测试 | **20/20 项通过** |
| GitHub Actions（已验证运行） | **50 项通过**，1 项因无本地模型而按预期跳过；流程检查通过 |

[最终验收记录](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/integration-validation.md) · [已验证的 CI 运行](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/actions/runs/48184575057) · [验收清单](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/requirements.md) · [AI 使用说明](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/ai-assistance.md)

> [!NOTE]
> **适用范围：** 本项目为单设备本地课程原型，使用互相独立的合成数据记录，并非真实机器的连续时间序列、生产级报警系统、剩余寿命预测或校准故障概率。数据过期检测依赖正常运行的 Node-RED 与 ThingsBoard。正式展示电脑上的彩排及课程提交要求仍需确认。原始数据、模型产物、凭据及本地环境不提交 Git。OPC UA 仅为报告讨论主题，未实现。

<details>
<summary><b>main 初始框架（仅供参考）</b></summary>

原始框架保留开发历史。其演示服务有意返回 `model_ready: false`，有效预测请求返回 `503 MODEL_NOT_READY`，不包含训练完成的模型。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m unittest discover -s tests -v
python -m iot.simulator --example
python -m ml.predict_api
```

```sh
curl -fsS http://127.0.0.1:8000/health
curl -i -H 'Content-Type: application/json' \
  --data-binary @docs/contracts/examples/sensor-input.json \
  http://127.0.0.1:8000/predict
```

初始框架使用 Python 3.9 或更新版本，无效输入返回 HTTP 422。可选 MQTT 发布器需要 `python -m pip install -r iot/requirements.txt`。`.env.example` 仅记录环境变量名称，初始框架不会自动加载 `.env`。

[ML 初始框架](ml/README.md) · [IoT 初始框架](iot/README.md) · [项目计划](docs/project-plan.md) · [可复现性](docs/reproducibility.md)

</details>

---

<p align="center"><sub>课程项目 · Smart Services und -Devices · Hochschule Bielefeld</sub></p>
