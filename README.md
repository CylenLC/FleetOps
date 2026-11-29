# FleetOps · 智慧车队

面向中小型物流公司的车队经营与报销小程序。一个 uni-app 应用提供老板端和司机端。FastAPI 将业务数据写入 SQLite，凭证图片存放在后端本地目录，全部核心业务可用账号密码在手机页面完成。

## 本地试用

需要 Python 3.11 或更高版本、uv 和 Node.js 22 或更高版本。在仓库根目录执行：

```sh
uv sync --project backend --locked
npm ci --prefix frontend
./scripts/demo-backend.sh
```

另开一个终端，在仓库根目录执行：

```sh
npm --prefix frontend run dev:h5
```

打开 [H5 操作台](http://localhost:5173) 和 [API 文档](http://localhost:8000/docs)。

| 角色 | 账号 | 密码 |
| --- | --- | --- |
| 老板 | `demo-owner` | `FleetOps-Demo-2026!` |
| 司机 | `demo-driver1` 至 `demo-driver5` | `FleetOps-Driver-2026!` |

`demo-backend.sh` 会创建随机 JWT 密钥并重复使用同一套演示数据。演示数据的 SQLite 路径是 `data/demo/db/fleetops.db`，凭证目录是 `data/demo/uploads`。空白安装分别使用 `data/db/fleetops.db` 和 `data/uploads`。

## 空白安装

```sh
./scripts/init-env.sh
uv run --project backend python -m app.cli migrate
uv run --project backend python -m app.cli create-owner my-owner --name "车队管理员"
uv run --project backend uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000
```

创建老板时在终端交互输入密码。开发和演示数据路径应分开使用。

## 构建与验收

```sh
uv run --project backend pytest backend/tests -q
npm --prefix frontend run type-check
npm --prefix frontend test
npm --prefix frontend run build:h5
npm --prefix frontend run build:mp-weixin
(cd frontend && npx playwright install chromium)
./scripts/e2e.sh
```

H5 产物位于 `frontend/dist/build/h5`，小程序产物位于 `frontend/dist/build/mp-weixin`。验收脚本使用临时数据库和本地 Chromium。也可设置 `FLEETOPS_CHROME` 指定已有的 Chromium 可执行文件。

- [产品需求](docs/product.md)
- [架构与财务口径](docs/architecture.md)
- [数据库设计](docs/database.md)
- [API 说明](docs/api.md)
- [本地运行、Docker、备份与恢复](docs/local-development.md)
- [微信开发者工具与上线配置](docs/wechat.md)
- [老板端使用说明](docs/owner-guide.md) · [司机端使用说明](docs/driver-guide.md)
- [业务验收记录](docs/acceptance.md)
