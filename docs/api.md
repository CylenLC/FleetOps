# API 说明

业务路径统一以 `/api/v1` 开头。本机后端启动后可使用 [Swagger UI](http://localhost:8000/docs) 和 [OpenAPI JSON](http://localhost:8000/openapi.json)。健康检查使用 `GET /api/v1/health`。

| 路径 | 方法和权限 |
| --- | --- |
| `/auth/login`、`/auth/wechat` | POST，账号密码或微信授权码，公开认证入口 |
| `/auth/logout`、`/users/me/password` | POST，认证账号 |
| `/auth/wechat/bind`、`/auth/wechat/unbind` | POST，已认证司机再次验证当前密码 |
| `/users/me` | GET，当前账号 |
| `/vehicles`、`/vehicles/{id}` | GET、POST、PUT，老板 |
| `/vehicles/{id}/assignments`、`/drivers/{id}/assignments` | GET，老板查看相应分配历史 |
| `/drivers`、`/drivers/{id}`、`/drivers/{id}/assignment`、`/drivers/{id}/reset-password` | GET、POST、PUT，老板 |
| `/driver/vehicle`、`/driver/vehicles?day=YYYY-MM-DD` | GET，司机本人当前车及发生日可选车辆 |
| `/customers`、`/customers/{id}`、`/settings/company` | GET、POST、PUT，老板 |
| `/categories`、`/categories/{id}` | GET，认证用户。POST 及 PUT，老板 |
| `/incomes`、`/incomes/{id}`、`/incomes/{id}/receipts` | GET、POST，老板 |
| `/expenses`、`/expenses/{id}`、`/expenses/{id}/submit` | GET、POST、PUT，老板或符合记录权限的司机 |
| `/expenses/{id}/revoke` | POST，老板。撤销须填写原因 |
| `/attachments/expenses`、`/attachments/incomes` | POST，multipart 表单字段 `file`。收入凭证仅老板上传 |
| `/attachments/{uuid}` | GET，鉴权后返回图片内容。DELETE，上传者可以清理自己的未关联图片 |
| `/reimbursements` | GET，老板查看全部，司机强制限定为本人 |
| `/expenses/{id}/reimbursements`、`/reimbursements/{id}/reverse` | POST，老板，确认支付或更正付款 |
| `/stats/dashboard`、`/stats/reimbursements` | GET，老板 |
| `/stats/driver` | GET，当前司机 |

登录返回 `access_token` 及用户信息。认证请求使用 `Authorization: Bearer <token>`。分页提供 `page_number`、`limit` 及 `items`、`total`、`page`、`limit`。日期参数使用 ISO 格式。金融写接口、费用创建修改提交及撤销使用 `Idempotency-Key`，一次操作重试应复用标识和原参数。费用编辑使用服务端最近返回的 `revision`。

错误形状为 `{"error":{"code":"…","message":"…"}}`，表单验证包含 `fields`，其中有字段路径和提示。账号失效返回 401，角色越权返回 403，司机访问其他司机的具体费用或附件返回 404，重复或状态冲突返回 409，参数错误返回 422，服务暂时不可用返回 503。

## 经营报表

`GET /stats/dashboard` 接受 `period=month|last_month|quarter|year|custom`，同时保留 `today|week|all`。自定义区间传入包含首尾的 `start` 和 `end`，结束日最晚为今天。可按 `vehicle_id`、`driver_id` 和 `category_id` 限定范围，费用分类只限定支出。财务金额以分返回，结余率和分类占比以基点返回，收入为零时结余率为 `null`。

- `comparison` 返回实际比较起止日期、收入、费用和结余。进行中的自然期使用相等的已过日数，若上一自然期更短则使用紧邻本期起点的等长窗口。上月和前一自然月均使用完整月份，自定义使用紧邻的等长日期窗口。
- `trend` 含每段的金额与可直接用于账单过滤的 `start` 和 `end`。45 日以内按日、46–112 日按周、更长及累计按月。周从周一开始，首尾按所选范围裁剪。
- `rankings` 提供车牌、车型、结余率、待收运费与是否存在经营流水，`categories` 来源于已入账费用。
- `view=overview` 返回首页使用的摘要和走势。其 `backlog` 为全期当前待收运费与待报销金额。
- 周期的待收和待报销表示所选业务日期范围内单据的当前未结额。实际收款与实际报销继续按付款日期统计。
