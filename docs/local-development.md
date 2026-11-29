# 本地运行与运维

基础安装步骤见 [README](../README.md)。项目根的 `.env` 是后端配置，初次运行可执行 `./scripts/init-env.sh` 生成随机签名密钥。演示环境与空白业务环境可使用不同端口和独立路径。

| 路径 | 用途 |
| --- | --- |
| `data/db/fleetops.db` | 默认 SQLite 数据库，WAL 工作文件位于同目录 |
| `data/uploads/{expenses,incomes}` | 默认私有凭证目录 |
| `data/demo/{db,uploads}` | 独立演示库及其附件 |
| `data/backups` | 建议的本地备份目录，由命令按需创建 |
| `data/logs` | 可供运行环境放置服务日志 |

分别使用 `FLEETOPS_DB_PATH`、`FLEETOPS_UPLOAD_PATH` 调整存储。相对路径以项目根为基准。默认 H5 开发和预览服务器将 `/api` 代理到 `127.0.0.1:8000`。监听 0.0.0.0 后，同一局域网的手机可用 `http://电脑局域网地址:5173` 验证。修改后端端口时通过 `FLEETOPS_DEV_API=http://127.0.0.1:端口` 启动前端。

## 备份、恢复及清理

```sh
uv run --project backend python -m app.cli backup data/backups/fleetops-2026-11-30.zip
uv run --project backend python -m app.cli restore data/backups/fleetops-2026-11-30.zip data/restored
uv run --project backend python -m app.cli cleanup-uploads --older-than-hours 24
```

三个命令分别使用配置中的来源路径、指定的恢复目录以及当前配置的附件目录。对演示数据执行备份时显式设置 `FLEETOPS_DB_PATH=data/demo/db/fleetops.db` 和 `FLEETOPS_UPLOAD_PATH=data/demo/uploads`。快照短暂持有 SQLite 写锁，通过 SQLite Backup API 纳入 WAL 已提交的数据，再封装相同快照的附件和校验和。图片缺失时备份会失败。恢复要求新目录，并校验文件哈希、SQLite 完整性、外键及附件对应关系。恢复后先将服务指向新目录核对，再切换正式路径。

## Docker Compose

```sh
./scripts/init-env.sh
docker compose --env-file .env -f deploy/compose.yml up --build -d
docker compose --env-file .env -f deploy/compose.yml exec api \
  uv run --project backend --no-sync python -m app.cli create-owner my-owner --name "本地管理员"
```

Compose 默认将 H5 暴露在 `http://127.0.0.1:8080`，FastAPI 暴露在 `http://127.0.0.1:8000`。容器共享同一个本地数据卷，迁移在服务启动前执行；H5 通过同源代理使用 API。该配置用于本机开发和试运行。
