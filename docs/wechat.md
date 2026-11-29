# 微信开发者工具

1. 在本机启动 FastAPI 并确认 `/api/v1/health` 可访问。
2. 在项目根构建 `npm --prefix frontend run build:mp-weixin`。在微信开发者工具导入 `frontend/dist/build/mp-weixin`，类型选小程序。没有正式 AppID 时用工具可用的测试模式做账号密码联调。
3. 本地默认 API 地址为 `http://127.0.0.1:8000`。开发者工具本机联调可按需临时禁用域名校验。手机预览时使用电脑可达的地址并按当前微信开发配置处理合法域名校验：
   ```sh
   VITE_API_BASE=http://192.168.1.10:8000 npm --prefix frontend run build:mp-weixin
   ```
   示例 IP 需替换为电脑的局域网地址。若设备或发布模式要求合法域名和 HTTPS，使用已配置的 HTTPS API 域名。
4. 发布构建使用自己的真实 AppID 及 HTTPS 后端地址。可在微信开发者工具导入时选择真实 AppID，也可在本地 `frontend/src/manifest.json` 的 `mp-weixin.appid` 填入再构建。
5. 在真实后端设置 `FLEETOPS_WECHAT_APP_ID`、`FLEETOPS_WECHAT_APP_SECRET`。在微信后台为 HTTPS API 配置 request、uploadFile 和 downloadFile 合法域名。先用司机账号登录，在「我的」通过当前密码绑定微信，再测试微信登录及解绑。

上线前设置 `FLEETOPS_ENVIRONMENT=production`，使用独立的随机签名密钥、全新或已迁移的业务数据库、由服务账号独占的文件目录、HTTPS 反向代理及明确的 CORS 来源。小程序配置只包含 API 地址和 AppID。AppSecret 保留在后端。公开网络部署时，在反向代理对登录接口启用访问频率限制，并定期做备份和独立恢复演练。

参考 [uni-app CLI](https://uniapp.dcloud.net.cn/quickstart-cli.html) 和 [微信小程序登录文档](https://developers.weixin.qq.com/miniprogram/dev/framework/open-ability/login.html)。
