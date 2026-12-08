# SMSD_Smart_Maintenance

<p>
<a href="README.md"><kbd>English</kbd></a>
<a href="README.de.md"><kbd>Deutsch</kbd></a>
<a href="README.zh-CN.md"><kbd><strong>中文</strong></kbd></a>
</p>

Smart Maintenance 是由 **Haocheng Feng** 和 **Luca Siewecke** 共同完成的两人学生项目。项目目标是根据 AI4I 2020 数据记录识别机器故障风险，并通过物联网服务展示结果。

**项目进展（2026 年 12 月 9 日）。** 展示原型位于 [`integration/ml-iot`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/integration/ml-iot)。AI4I 2020 → MQTT → Node-RED → FastAPI → ThingsBoard 全链路在本地通过验证，包括全新 Docker 数据卷的安装验证。无效输入、API 超时、MQTT 中断和恢复均已实测。15 秒未接收新数据时，仪表盘显示 `stale`，不会把旧预测当成当前结果。

- **[现场演示手册](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/demo-runbook.md)** — 环境准备与展示步骤
- [最终验收与测试结果](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/integration-validation.md) — 51 项 Python 测试、20 项 Node-RED 测试及真实全链路验证
- [模型评估及适用范围](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/ml-phase2-results.md) — 独立测试集 F1 82.96%、召回率 82.35%、精确率 83.58%
- [验收清单](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/blob/integration/ml-iot/docs/requirements.md)

12 月 14 日展示请使用联调分支；`main` 保留原始项目框架。仍需双方确认正式演示电脑上的彩排与课程提交要求。

## 系统架构

数据记录回放 → 传感器模拟器 → Mosquitto MQTT → Node-RED → HTTP 预测 API → Node-RED → ThingsBoard 仪表盘。

回放对象是数据集中的独立记录，不代表真实机器的连续时间序列。ThingsBoard 是主要仪表盘。OPC UA 作为报告中的讨论主题，目前尚未实现。

## 任务分工（投入尽量保持 50:50）

| 工作范围 | 主要负责人 | 共同职责 |
| --- | --- | --- |
| 探索性数据分析（EDA）、数据清洗、特征工程、ML 训练与评估、预测 API | Haocheng | 接口契约评审与集成 |
| 传感器模拟器、MQTT、Node-RED、ThingsBoard、仪表盘与警报 | Luca | 接口契约评审与集成 |
| 集成、测试、报告、幻灯片和演示 | 双方 | 均衡投入并相互评审 |

## 仓库目录

- `ml/`：API 脚手架、EDA 与训练任务说明，以及 Notebook 和模型占位目录。
- `iot/`：CSV 回放模拟器脚手架，以及 MQTT、Node-RED 和 ThingsBoard 指南。
- `docs/`：项目计划、需求、数据契约、复现说明和报告提纲。
- `data/`：数据来源记录说明，以及已由 Git 忽略的本地原始数据和处理后数据目录。
- `tests/`：使用 Python 标准库编写的契约、模拟器和 API 脚手架检查。

## 在 `main` 上运行基础检查

在仓库根目录执行以下命令，使用 Python 3.9 或更新版本（团队计划统一使用 3.11）：

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m unittest discover -s tests -v
python -m iot.simulator --example
python -m ml.predict_api
```

在另一个终端中执行：

```sh
curl http://127.0.0.1:8000/health
curl -i -H 'Content-Type: application/json' \
  --data-binary @docs/contracts/examples/sensor-input.json \
  http://127.0.0.1:8000/predict
```

`/health` 返回 `model_ready: false`；有效的 `/predict` 请求返回 **503 MODEL_NOT_READY**，不会编造预测结果。无效输入返回 422。当前服务器仅用于本地开发，不是生产部署。

可选的 MQTT 发布功能需要先执行 `python -m pip install -r iot/requirements.txt`。ML 实验依赖单独列在 `ml/requirements.txt` 中，运行脚手架检查不需要安装这些依赖。环境配置、数据获取、实验记录和当前限制见[复现说明](docs/reproducibility.md)。

## 协作方式

使用 `feature/ml`, `feature/iot`, `integration/ml-iot` 等分支，并在合并前共同评审改动。任何接口契约变更都应先达成一致，再分别修改两侧实现。不要提交原始数据、凭据、本地环境文件或训练产物。`.env.example` 仅用于说明配置项名称；真实值应通过本地环境加载。目前没有自动加载 `.env` 的功能。

建议先阅读[项目计划](docs/project-plan.md)、[需求清单](docs/requirements.md)、[JSON 契约](docs/data-contract.md)，以及 [ML](ml/README.md) / [IoT](iot/README.md) 任务指南。上述详细文档目前为英文。
