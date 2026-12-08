# ACT 策略部署

[run-act-deploy.ps1](../scripts/run-act-deploy.ps1) 在 Windows 工控机上启动或接入 HAL 和后端，等待 `/api/policy/observation` 返回 14 维状态，再通过 Conda 运行外部 `act_deploy.py`。使用前需准备模型、外部部署程序及对应的硬件环境。

## 启动参数

在仓库根目录运行脚本。按现场路径设置 `-DeployDir`（包含 `act_deploy.py` 的目录）、`-CheckpointDir`、`-Checkpoint`、`-CondaExe` 和 `-CondaEnv`。脚本将模型目录参数 `CheckpointDir` 和 `Checkpoint` 拼接后传给部署程序，默认子目录为 `pretrained_model`。

~~~powershell
.\scripts\run-act-deploy.ps1 -DeployDir $deployDir -CheckpointDir $checkpointDir
~~~

上述命令使用预先设置的两个目录变量。默认推理模式省略 `--send`，仍会启动真实 HAL、接入相机并读取状态。默认启动分支会重启 HAL、替换指定端口上的后端并停止前端监听进程。`-WithFrontend` 改为启动完整工作站栈；`-Send` 会把真实动作发送开关传给外部程序。外部脚本的版本及接口兼容性需要在部署机核对。

## 核对模型与设备

| 项目 | 当前脚本与接口约定 |
| --- | --- |
| 相机 | `-CameraIds` 默认 `0,1,2`，依次传给 `global`、`wrist_left`、`wrist_right`。实际枚举号由部署机决定，运行前逐路核对画面。 |
| 状态与动作 | 14 维，按操作者左、右顺序排列，每侧 6 个运动分量和 1 个夹爪分量。平移用 μm，模型旋转用 mdeg，夹爪开口用 mm。完整字段与兼容性要求见[数据契约](data-contract-and-deployment.md)。 |
| 默认限幅 | `-MaxTranslationUm 50`、`-MaxRotationDeg 0.02`、`-MaxGripperMm 0.2`。旋转限幅参数的单位为度。 |
| 后端 | 默认端口为 `18082`。连接被拒绝时检查后端进程及观察接口；相机读取失败时检查设备占用、角色顺序和实际枚举号。 |

输出 `sent=False` 表示该步未发送动作。若方向、侧别或相机对应关系有误，先核对模型契约、轴符号和接线。全部默认值及传给外部程序的参数见[脚本参数与调用实现](../scripts/run-act-deploy.ps1)。
