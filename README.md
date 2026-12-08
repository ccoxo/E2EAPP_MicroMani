# MicroMani / AppStation

MicroMani 是双臂微操作工作站的软件。操作者可以在 React 界面查看运动与力反馈、使用 Omega.7 主手遥操作、录制 LeRobot 数据集并回放。FastAPI 后端管理配置、遥测、录制和策略接口，Windows C++ HAL 通过 DDS 接收控制命令，执行运动与力安全检查。

## 从哪里开始

| 我想做什么 | 入口 |
| --- | --- |
| 理解一次操作怎样从页面到达硬件 | [代码阅读指南](docs/CODE_READING_GUIDE.md) |
| 按文件或符号定位实现与测试 | [源码索引](docs/SOURCE_INDEX.md) |
| 开发前端、运行测试或预览页面 | [前端开发与预览](frontend/README.md) |
| 查标定、录制、回放或策略部署 | [项目文档目录](docs/README.md) |
| 部署到工控机 | [HAL 构建说明](hal/README.md) · [DDS 通信与配套构建](docs/dds-bridge.md) · [数据契约与部署](docs/data-contract-and-deployment.md) |
| 追溯旧方案、验证记录和分支历史 | [历史归档](docs/archive/) · [2026-09-18 源码上传记录](docs/archive/xie-upload-2026-09-18.md) |

## Windows 启动入口

- **本地界面联调**使用 [start-ui.ps1](scripts/start-ui.ps1)。它会复用端口上已就绪的服务；需要新启后端时会选择测试 HAL。使用前准备好项目 Python 虚拟环境和前端依赖。
- **工控机完整启动**使用 [Start-App.cmd](Start-App.cmd)，服务编排见 [start-stack.ps1](scripts/start-stack.ps1)，停止入口为 [Stop-App.cmd](Stop-App.cmd)。工控机需具备设备 SDK、原生 DDS 绑定、同源构建的 HalServer.exe 和 JodellGripperWorker.exe，以及与现场接线相符的配置。
- **局域网访问**使用服务电脑的 IPv4 和默认前端端口 5174，API 与 WebSocket 默认连接同一主机的 18082 端口。启动栈会把自定义 BackendPort 传给前端构建。独立构建可设置 VITE_BACKEND_PORT，也可通过 VITE_API_BASE 和 VITE_WS_URL 指定完整地址。允许局域网访问时，Windows 防火墙需放行相应端口。

## 仓库布局

| 目录 | 职责与源码入口 |
| --- | --- |
| [frontend/](frontend/) | React、TypeScript 和 Zustand。页面从 [App.tsx](frontend/src/App.tsx) 进入，[API](frontend/src/api/index.ts) 和[遥测状态](frontend/src/stores/telemetry.ts) 连接后端。 |
| [backend/](backend/) | Python 3.12+ 与 FastAPI。[app.py](backend/app.py) 定义路由，[app_factory.py](backend/app_factory.py) 装配服务，[dataset_recorder.py](backend/services/dataset_recorder.py) 管理录制。 |
| [hal/](hal/) | C++20 设备执行层，包括[原生遥操作](hal/src/NativeTeleopController.cpp)和[力安全锁存](hal/src/ForceSafetyLatch.cpp)。 |
| [scripts/](scripts/) · [deployment/](deployment/) | 工作站启停、构建辅助与诊断脚本，以及保留的夹爪反馈部署入口。 |
| [docs/](docs/README.md) | 操作说明、接口与数据契约、源码导航及历史记录。 |

数据集与策略接口按操作者左、右侧排列，HAL 与原始遥测使用硬件侧顺序。对接外部模型时，先核对[数值通道契约](docs/data-contract-and-deployment.md)。提交代码和交付实机产物分别遵循[项目协作约定](AGENTS.md)与[上传、验证及部署要求](docs/github-upload-contract.md)。
