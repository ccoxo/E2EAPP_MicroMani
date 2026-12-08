# AppStation 前端

前端提供硬件状态、设置、录制、数据集和策略页面。路由见 [App.tsx](src/App.tsx)，HTTP 客户端见 [api/index.ts](src/api/index.ts)，连接与遥测状态见 [telemetry.ts](src/stores/telemetry.ts)。

## 构建与预览

在新检出的仓库根目录运行以下命令。开发机需要 Node.js 和 npm，依赖版本由 [package-lock.json](package-lock.json) 固定。

~~~powershell
npm --prefix frontend ci
npm --prefix frontend run build
npm --prefix frontend run preview
~~~

预览服务从 frontend/dist 加载生产构建，默认端口为 4173。页面使用后端服务获取实时状态。联调测试 HAL 或启动工控机完整栈时，使用[工作站启动入口](../README.md)。

## 常用检查

~~~powershell
npm --prefix frontend run typecheck
npm --prefix frontend test -- src/App.test.tsx
npm --prefix frontend test -- src/views/ApiEntrySafety.test.tsx
npm --prefix frontend run lint
~~~

可用命令见 [package.json](package.json)。开发命令 npm run dev 会先构建，再通过 [serve-dist.mjs](scripts/serve-dist.mjs) 在 5173 端口提供页面。修改连接生命周期、相机显示或控制状态时，可参考[前端验证流程](../docs/ai/frontend.md)。
