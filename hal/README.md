# AppStation HAL

HAL 是微操作工作站的 Windows C++20 硬件执行层。[LTDMCDriver](src/LTDMCDriver.cpp) 驱动运动控制卡，[Omega7Driver](src/Omega7Driver.cpp) 读取主手，[NativeTeleopController](src/NativeTeleopController.cpp) 执行主从映射。Python 后端通过 [DdsHalClient](../backend/hal_client/dds_client.py) 发送命令并订阅状态。进程的 HTTP 接口用于本机健康诊断。

## 构建与部署

在工控机上准备 MSVC x64、设备 SDK 和 Fast-DDS/Fast-CDR。核对[构建脚本](build_hal.cmd)中的工具链与库路径，以及[启动脚本](../scripts/start-hal.ps1)期望的运行时 DLL。仓库只提供源码，厂商文件需在部署机安装。

从仓库根目录执行下面的命令可运行脚本内的 ForceCoreTests，并在 `hal/build/` 生成 `HalServer.next.exe` 和 `JodellGripperWorker.next.exe` 两个候选程序。

~~~powershell
.\hal\build_hal.cmd --build-only
~~~

正式部署时配套更新同源构建的两份程序。变更原生 DDS 绑定时还要重建后端传输 DLL。构建入口、环境变量与本机共享内存要求见 [DDS 通信说明](../docs/dds-bridge.md)。服务启动后可用 [check-hal.ps1](../scripts/check-hal.ps1) 核对健康状态与能力。

## 离线检查

[CMake 配置](CMakeLists.txt)支持关闭厂商 SDK，在独立目录构建核心库和相应的离线测试目标。完整 HalServer 构建仍需要 Fast-DDS 头文件和库。离线目标与实机验收范围见 [HAL 验证流程](../docs/ai/hal.md)。

执行侧限位、急停与遥操作的调用链见[运动执行架构](../docs/motion-executor-architecture.md)。数据侧顺序、部署约束和历史验证范围见[数据契约与部署说明](../docs/data-contract-and-deployment.md)。
