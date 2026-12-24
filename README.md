# 电商访客购买意愿数据分析（UCI 公开数据集）

基于 UCI Machine Learning Repository 的真实公开数据集 **Online Shoppers Purchasing Intention**（12,330 次网站会话、18 个字段），使用 **Python 标准库**（零第三方依赖）完成数据质量核查、双口径转化率对比、多维分组分析与运营建议输出。

> 项目性质：个人公开数据分析项目（非企业店铺真实后台数据）。数据来源真实公开、出处可查，结果一键可复现。

## 快速运行
环境：Python 3.8+（无需安装 pandas/matplotlib）。

```bash
python analyze.py
# Windows 如配置了 py 启动器，也可运行：py analyze.py
```

运行成功输出：
```
分析完成：总行数 12330，成交 1908，整体转化率 15.47%，完全重复 125 行
```
随后可直接用浏览器打开 `分析报告.html`（内嵌 SVG 矢量图表），或查看 `分析报告.md` 与 `results/` 下的 CSV 明细。

## 关键分析结论（均由脚本自动计算并写入报告）
- **整体转化**：原始 12,330 次会话成交 1,908 次，整体转化率 **15.47%**。
- **双口径对照**：存在 125 行所有字段完全相同的记录；主口径保留原始数据，同时给出去重后 12,205 条（转化率 **15.63%**）对照，主结论一致。
- **访客类型**：新访客转化率 **24.91%**（1,694 次会话）高于回访访客 **13.93%**（10,551 次会话，占比 85.57%）。
- **周末效应**：周末转化率 **17.4%** 高于工作日 **14.89%**（+2.51 个百分点），但周末流量占比仅 **23.26%**，总成交单量仍集中在工作日（499 次 vs 1,409 次）。
- **月份结构**：11 月转化率最高（**25.35%**），10 月（20.95%）、9 月（19.2%）次之；样本最多的 5 月为 3,364 次、转化率 10.85%。注意数据集中不含 4 月（Apr）记录。
- **PageValues 口径耦合**：PageValues=0 的会话转化率仅 **3.85%**，但 PageValues>0 的 2,730 次会话中有 1,538 次成交（约 56%），说明 PageValues 与交易结果存在口径耦合，报告中只作结构观察、不作因果归因。
- **跳出率**：BounceRates=0 的会话转化率 **18.77%**，区间 (0.05, 0.2] 的会话转化率降至 **1.29%**（本数据集 BounceRates 上限为 0.2）。

## 数据处理与防错设计（面试/复盘重点）
1. **布尔字段大小写坑**：CSV 中 `Revenue` 和 `Weekend` 取值为大写 `'TRUE'`/`'FALSE'`。脚本用 `parse_bool()` 统一解析并对未知值抛错，同时用断言校验成交总数（防止误写 `== 'True'` 导致成交数静默变为 0 却不报错）。
2. **不强行删重**：125 行全字段相同没有会话唯一 ID 证明是误录，因此保留原始主口径 + 去重对照口径两套结果。
3. **金额/时长统计口径**：商品相关页停留时长平均数（1,194.75 秒）远高于中位数（598.94 秒），描述典型会话使用中位数避免被极端长停留拉高。
4. **报告零手抄**：Markdown、HTML 和 `results/summary.json` 全部由脚本内变量生成，改代码重跑后数字自动同步，不会出现图文不一致。

## 目录结构
```text
├── online_shoppers_intention.csv   # UCI 原始数据（CC BY 4.0）
├── analyze.py                      # 纯标准库分析脚本（含自检断言）
├── results/                        # 7 张分组明细 CSV + summary.json
├── charts/                         # 3 张 SVG 矢量图表（月份 / PageValues / 访客类型）
├── 分析报告.md                      # 分析报告（含分组表格）
├── 分析报告.html                    # 浏览器可读图文版报告（引用 charts/ 下 SVG）
├── README.md
└── .gitignore
```

## 数据来源与许可
- Dataset: Online Shoppers Purchasing Intention Data Set
- Authors: C. Okan Sakar, S. O. Polat, M. Katircioglu, Y. Kastro
- Repository: UCI Machine Learning Repository (https://archive.ics.uci.edu/dataset/468/online+shoppers+purchasing+intention+dataset)
- License: Creative Commons Attribution 4.0 (CC BY 4.0)
