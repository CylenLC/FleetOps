# 数据可视化精修验收

基线为 `b3ca0ac`。前后截图用同一演示库和统计范围，由浏览器实际运行 H5 生产构建生成。金额边界用另一临时 SQLite 库录入测试单据。

| 页面和场景 | 改前 | 改后 |
| --- | --- | --- |
| 390px 首页两点结余走势图 | [原图](before/home-two-points-390.png) | [新版](after/home-two-points-390.png) |
| 390px 两点分组柱线图 | [原图](before/fleet-month-390.png) | [新版](after/fleet-month-390.png) |
| 390px 趋势点选 | [原图](before/fleet-selection-390.png) | [新版](after/fleet-selection-390.png) · [有流水的选中段](after/fleet-active-selection-390.png) |
| 390px 费用构成 | [原图](before/composition-390.png) | [新版](after/composition-390.png) |
| 390px 车辆经营对比 | [原图](before/vehicles-390.png) | [新版](after/vehicles-390.png) |
| 320px 单车按周走势 | [原图](before/vehicle-trend-320.png) | [新版](after/vehicle-trend-320.png) |
| 320px 单车按月走势 | [原图](before/vehicle-year-320.png) | [新版](after/vehicle-year-320.png) |

补充场景：[320px 单点极端负值](after/negative-single-320.png)、[320px 整月划到零值](after/zero-selection-month-320.png)、[430px 全年跨度](after/year-430.png)、[430px 负结余车](after/negative-vehicle-430.png)。

## 审查与调整

- 原组合图在负结余轴上会把正收入和正费用的柱底画到绘图区底端。本版共用 uni-app 画布，将柱底和零值统一定位到金额零线，选中参考线只表达日期。
- 390px 双点组合图高度从 186px 缩至 135px，柱宽按实测绘图区增至约 36px。大范围继续减密横轴标签。数字使用按量级选择的元、千元、万元和亿元。
- 费用结构用全额比例带和可点击分类条。分类由实际账簿返回，条形和比例带用同一颜色映射。车辆经营结余用居中零点区分正负，零结余绘制零点，无经营数据以文字呈现。
- 独立审查确认 H5 图像和金额表达正确，并指出极端金额入口比另一列多一行。最终将两列都分为标签和金额两行，重拍新版车辆对比时保留正常视口。旧版长截屏中，固定顶栏盖住了首辆车的一部分，其余车辆行保留原图。

## 实际验证

| 检查 | 结果 |
| --- | --- |
| 后端财务回归 | Pytest 16 项通过，继续覆盖分次收款、报销、区间对账及空车 |
| 前端与构建 | 逻辑 6 项通过，Vue 类型检查、H5 和微信小程序构建通过 |
| Chrome 手机视口 | Playwright 6 项通过。320px 单点费用 ¥1,000,000,000.00 测试检查收入柱像素为零，费用柱像素均在零线上方。测试从真实整月图横划到 ¥0.00，检查 430px 全年跨度、空态、正负与零结余区分、9 个类别展开和极小占比 |
| 微信小程序开发者工具 | iPhone 12/13 模拟器实际渲染季度图。点选 11 月 30 日当周显示收入 ¥112,305.00、费用 ¥17,000.00 和「截至今天」。向左拖动后，选中 10 月 26 日至 11 月 1 日，显示收入 ¥31,010.00、费用 ¥0.00。模拟器渲染截图已在本次运行记录中查看 |
| 实体机 | 当前环境只连接到模拟器。待在 iOS 和 Android 实体机复测触摸滑动、纵向滚动切换、触点精细命中和屏幕清晰度 |

设计规范见 [Fleet Ledger 设计与维护](../README.md)。H5 和微信构建产物位于 `frontend/dist/build/h5` 及 `frontend/dist/build/mp-weixin`。
