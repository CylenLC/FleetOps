# Fleet Ledger 视觉精修验收

本轮基于 `fleet-ledger-redesign` 的 `a45db37`。改前和改后均从 H5 构建运行，使用同一隔离演示库、同一车牌和同一批单据。标准截图为 390 × 844 CSS 像素，停车录入对比使用 ¥23.45。截图只填写金额，实际提交由另一临时数据库中的回归测试执行。

| 页面 | 改前 | 改后 |
| --- | --- | --- |
| 司机首页 | [原图](before/driver-home.png) | [新版](after/driver-home.png) · [320px](after/driver-home-320.png) |
| 停车费录入 | [原图](before/parking-entry.png) | [新版](after/parking-entry.png) · [320px](after/parking-entry-320.png) |
| 费用类别选择 | [原图](before/categories.png) | [新版](after/categories.png) |
| 司机费用流水 | [原图](before/driver-records.png) | [新版](after/driver-records.png) |
| 司机报销 | [原图](before/reimbursement-history.png) | [新版](after/reimbursement-history.png) |
| 老板首页 | [原图](before/owner-home.png) | [新版](after/owner-home.png) |
| 经营费用账簿 | [原图](before/owner-bills.png) | [新版](after/owner-bills.png) · [320px](after/owner-bills-320.png) |
| 运输收入账簿 | [原图](before/income-ledger.png) | [新版](after/income-ledger.png) |
| 费用详情 | [原图](before/expense-detail.png) | [新版](after/expense-detail.png) · [320px](after/expense-detail-320.png) |
| 老板待报销 | [原图](before/reimbursement-queue.png) | [新版](after/reimbursement-queue.png) |
| 老板报销历史 | [原图](before/owner-reimbursement-history.png) | [新版](after/owner-reimbursement-history.png) |
| 车辆清单 | [原图](before/vehicles.png) | [新版](after/vehicles.png) |
| 车辆详情 | [原图](before/vehicle-detail.png) | [新版](after/vehicle-detail.png) |
| 经营分析 | [原图](before/analysis.png) | [新版](after/analysis.png) |
| 登录 | [原图](before/login.png) | [新版](after/login.png) |

## 独立设计审查与迭代

- 基线截图中，主按钮和快捷文字之间太紧，报销区前后留白不均，车辆框线和粗等宽金额压过业务内容。新版以四个同规格线图标、系统字体等宽数字、车牌与文字状态重新组织这一屏。保养、停车、过路三笔同日同车费用共享日期，历史车辆仍能独立识别。
- 首轮截图中，账单和报销的标题重复，筛选与日期之间空白偏大，320px 的账簿只完整显示 4 条费用。压缩行距和筛选间隔、合并账单的选项与录入按钮后，独立复查确认同屏完整显示 6 条。390px 报销页可见同批 8 笔待办。
- 车辆详情将「费用明细」「收入明细」「司机历史」和费用类别分为两层，修正了窄屏最后一个标签独自折行。详情顶部用一条导航边界衔接正文。微信模拟器观察到相邻自定义组件之间未出现行边线，最终改为在每条流水内部绘制单条分隔线。
- 最终对照确认首页与类别弹层的加油机、扳手、停车标识、公路图形一致。收入用入账箭头，已付款报销用钱包。账单、报销、车辆在底栏具有各自的图形。

## 验证结果

| 检查 | 结果 |
| --- | --- |
| 浏览器尺寸和触控 | 12 个登录后页面在 320px、430px 无页面级横向溢出。司机四个快捷入口、「全部记录」和底栏实测宽高均至少 44px，四个 SVG 均解码成功。另检查 390px 标准截图 |
| H5 与业务回归 | H5 构建成功。Playwright 4 项通过，覆盖建档、凭证上传读取、报销与收款、单车对账、320px 停车费入账和失败重试 |
| 类型及金额逻辑 | Vue 类型检查通过。Node 3 项通过。Pytest 14 项通过，仍有 1 条测试客户端弃用提示 |
| 微信小程序 | 构建成功。开发者工具 iPhone 12/13 模拟器运行本地隔离演示项目，确认快捷图标、原生胶囊、底部安全区与停车类别预填。最终重编译后启动显示 0 错误 |
| 实体手机 | 本轮未做实体机拍照、软键盘遮挡和机型安全区域复测 |

构建目录为 `frontend/dist/build/h5` 和 `frontend/dist/build/mp-weixin`。样式和组件维护方式见[视觉规范](../README.md)。
