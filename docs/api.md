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
| `/expenses/{id}/decision`、`/expenses/{id}/revoke` | POST，老板。审核要求版本，驳回及撤销要求原因 |
| `/attachments/expenses`、`/attachments/incomes` | POST，multipart 表单字段 `file`。收入凭证仅老板上传 |
| `/attachments/{uuid}` | GET，鉴权后返回图片内容。DELETE，上传者可以清理自己的未关联图片 |
| `/reimbursements` | GET，老板查看全部，司机强制限定为本人 |
| `/expenses/{id}/reimbursements`、`/reimbursements/{id}/reverse` | POST，老板，确认支付或更正付款 |
| `/stats/dashboard`、`/stats/reimbursements` | GET，老板 |
| `/stats/driver` | GET，当前司机 |

登录返回 `access_token` 及用户信息。认证请求使用 `Authorization: Bearer <token>`。分页提供 `page_number`、`limit` 及 `items`、`total`、`page`、`limit`。日期参数使用 ISO 格式。金融写接口、费用创建修改提交审批及撤销使用 `Idempotency-Key`，一次操作重试应复用标识和原参数。费用编辑及审批使用服务端最近返回的 `revision`。

错误形状为 `{"error":{"code":"…","message":"…"}}`，表单验证包含 `fields`，其中有字段路径和提示。账号失效返回 401，角色越权返回 403，司机访问其他司机的具体费用或附件返回 404，重复或状态冲突返回 409，参数错误返回 422，服务暂时不可用返回 503。
