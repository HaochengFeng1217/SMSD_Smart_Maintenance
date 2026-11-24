# Smart Maintenance

<p>
<a href="README.md"><kbd>English</kbd></a>
<a href="README.de.md"><kbd>Deutsch</kbd></a>
<a href="README.zh-CN.md"><kbd><strong>中文</strong></kbd></a>
</p>

这是 **Haocheng Feng** 和 **Luca Siewecke** 在 Hochschule Bielefeld 的 *Smart Services und -Devices* 课程项目。ML 服务识别 AI4I 2020 合成制造数据中的单条记录是否发生故障。后续将通过 IoT 集成在 ThingsBoard 展示测量值和模型输出。

`feature/ml` 已提供训练管线、FastAPI 服务和独立 HTTP 演示。MQTT、Node-RED 和 ThingsBoard 有待联调。[验证记录](docs/phase3-validation.md) · [API 集成指南](docs/api-integration.md)

## 模型结果

最终选用的随机森林使用六项基础输入，并加入温差和机械功率。模型与决策阈值在验证集上选定。以 **0.23906** 为阈值，模型在 2,000 条测试记录上得到以下结果。

| 精确率 | 召回率 | F1 | 平均精确率（AP） | 检出的故障 | 漏报 | 误报 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 83.58% | 82.35% | 82.96% | 0.8821 | 56 / 68 | 12 | 11 |

AI4I 2020 是合成数据，标签表示当前记录是否发生故障，模型分数未经校准。数据划分、模型比较和适用范围见[实验报告](docs/ml-phase2-results.md)。

## 运行 ML 演示

演示使用 Python 3.11.11 和 [uv](https://docs.astral.sh/uv/getting-started/installation/)。首次克隆时执行以下命令。

```sh
git clone --branch feature/ml https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance.git
cd SMSD_Smart_Maintenance
uv python install 3.11.11
uv venv --python 3.11.11 .venv
source .venv/bin/activate
uv pip sync ml/requirements.lock.txt
uv pip install -r ml/requirements-api.lock.txt
```

[下载 CSV](ml/README.md#2-get-the-dataset)并保存为 `data/raw/ai4i2020.csv`，再生成本地模型并启动 API。

```sh
python -m ml.src.train
python -m uvicorn ml.api:app --host 127.0.0.1 --port 8000
```

另开一个终端，进入仓库根目录并激活同一个环境，然后执行以下命令。

```sh
curl -fsS http://127.0.0.1:8000/health
python -m ml.demo_client --limit 4
```

确认健康检查返回 `model_ready: true`。客户端会发送四条数据集记录，并验证 API 拒绝无效请求。服务器运行时可打开[交互式 API 文档](http://127.0.0.1:8000/docs)。测试、Notebook 执行与模型产物说明见 [ML 指南](ml/README.md)。

## 架构与分工

| 流程 | 数据路径 | 负责人 |
| --- | --- | --- |
| 独立 ML 演示 | AI4I 2020 CSV → HTTP 演示客户端 → FastAPI → 模型分数与故障标记 | Haocheng |
| 计划中的 IoT 集成 | CSV 回放 → Mosquitto MQTT → Node-RED → FastAPI → Node-RED → ThingsBoard | Luca（IoT）、Haocheng（API） |
| 项目交付 | 集成测试、文档和演示 | 双方 |

两个部分通过 [v1 JSON 契约](docs/data-contract.md)对接。[API 集成指南](docs/api-integration.md)说明请求与响应、单位、就绪状态、错误和 Node-RED 地址配置。

| 目录 | 内容 |
| --- | --- |
| [`ml/`](ml/README.md) | 数据分析、预处理和训练 Notebook、模型导出、FastAPI 与演示客户端 |
| [`iot/`](iot/README.md) | CSV 回放基础代码与 IoT 指南 |
| [`tests/`](tests/) | 数据集、模型、模拟器、契约和 API 测试 |
| [`data/`](data/README.md) | 数据存放路径与来源说明 |
| [`docs/`](docs/) | [项目计划](docs/project-plan.md)、[需求清单](docs/requirements.md)和 [Luca 交接文档](docs/luca-handoff.md) |

ML 改动在 `feature/ml` 开发，接口契约改动由双方评审。原始数据、凭据、本地环境和训练模型保留在 Git 之外。
