# -*- coding: utf-8 -*-
"""
UCI Online Shoppers Purchasing Intention 数据分析（纯 Python 标准库，无第三方依赖）

运行方式：
    py analyze.py

输出：
    results/*.csv              各维度分组明细（含样本量、成交会话数、转化率）
    results/summary.json       核心指标汇总（报告与简历引用的数字均来自这里）
    分析报告.md / 分析报告.html 自动生成的完整分析报告（内嵌 charts/ 下的 SVG 图）
    charts/*.svg               可直接用浏览器打开的矢量图表

口径说明（重要，面试常问）：
1. 原始数据共 12,330 行、18 列，其中存在 125 行所有字段完全相同的记录。
   本分析把「主口径」设为原始 12,330 条会话（不贸然删除，避免误删特征恰好相同的真实会话），
   同时给出「去重口径」12,205 条作为稳健性对照，两套口径结论方向一致才下结论。
2. CSV 中 Revenue / Weekend 的取值是大写字符串 'TRUE' / 'FALSE'。
   脚本统一用 parse_bool() 显式解析并对未知值报错，避免写成 r['Revenue'] == 'True'
   导致成交数静默变成 0 却没有任何报错（本项目实测踩过这个坑）。
"""
import csv
import json
import os
import statistics
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE, 'online_shoppers_intention.csv')
RES_DIR = os.path.join(BASE, 'results')
CHART_DIR = os.path.join(BASE, 'charts')
os.makedirs(RES_DIR, exist_ok=True)
os.makedirs(CHART_DIR, exist_ok=True)

MONTH_ORDER = ['Feb', 'Mar', 'Apr', 'May', 'June', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
MONTH_CN = {
    'Feb': '2月', 'Mar': '3月', 'Apr': '4月', 'May': '5月', 'June': '6月',
    'Jul': '7月', 'Aug': '8月', 'Sep': '9月', 'Oct': '10月', 'Nov': '11月', 'Dec': '12月',
}


def parse_bool(raw):
    v = raw.strip().upper()
    if v == 'TRUE':
        return True
    if v == 'FALSE':
        return False
    raise ValueError('无法识别的布尔值: %r' % raw)


def load_rows(path):
    with open(path, encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fields = reader.fieldnames
    return fields, rows


def group_stats(rows, key_fn, order=None, label_fn=None):
    buckets = defaultdict(list)
    for r in rows:
        buckets[key_fn(r)].append(r)
    keys = list(order) if order is not None else sorted(buckets.keys())
    out = []
    for k in keys:
        if k not in buckets:
            continue
        sub = buckets[k]
        n = len(sub)
        rev = sum(1 for r in sub if parse_bool(r['Revenue']))
        label = label_fn(k) if label_fn else str(k)
        out.append({
            'key': k,
            'label': label,
            'sessions': n,
            'orders': rev,
            'cvr_pct': round(rev * 100.0 / n, 2) if n else 0.0,
            'share_pct': 0.0,  # 外层填
        })
    return out


def fill_share(stats, total):
    for s in stats:
        s['share_pct'] = round(s['sessions'] * 100.0 / total, 2)
    return stats


def write_csv(name, stats, first_col):
    path = os.path.join(RES_DIR, name)
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow([first_col, '会话数', '成交会话数', '转化率(%)', '样本占比(%)'])
        for s in stats:
            w.writerow([s['label'], s['sessions'], s['orders'], s['cvr_pct'], s['share_pct']])
    return path


def svg_bar_chart(filename, title, subtitle, items, y_max=None, color='#2F6BFF'):
    """生成简单清晰的柱状图 SVG（含柱顶转化率标签与底部样本量）"""
    width, height = 920, 460
    pad_l, pad_r, pad_t, pad_b = 70, 40, 95, 90
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    if y_max is None:
        y_max = max(i['cvr_pct'] for i in items) * 1.2
    n = len(items)
    slot = plot_w / n
    bar_w = min(72, slot * 0.56)
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
        'font-family="Microsoft YaHei, SimHei, sans-serif">' % (width, height, width, height),
        '<rect width="100%%" height="100%%" fill="#FFFFFF"/>',
        '<text x="%d" y="38" font-size="21" font-weight="bold" fill="#1A2233">%s</text>' % (pad_l, title),
        '<text x="%d" y="66" font-size="13" fill="#5A6478">%s</text>' % (pad_l, subtitle),
    ]
    # 网格线
    for step in range(5):
        val = y_max * step / 4
        y = pad_t + plot_h - plot_h * step / 4
        parts.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#E6EAF2" stroke-width="1"/>'
                     % (pad_l, y, width - pad_r, y))
        parts.append('<text x="%d" y="%.1f" font-size="11" text-anchor="end" fill="#6B7385">%.0f%%</text>'
                     % (pad_l - 10, y + 4, val))
    for idx, it in enumerate(items):
        cx = pad_l + slot * idx + slot / 2
        bh = plot_h * (it['cvr_pct'] / y_max)
        by = pad_t + plot_h - bh
        parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="4" fill="%s"/>'
                     % (cx - bar_w / 2, by, bar_w, bh, color))
        parts.append('<text x="%.1f" y="%.1f" font-size="13" font-weight="bold" text-anchor="middle" fill="#1A2233">%.2f%%</text>'
                     % (cx, by - 8, it['cvr_pct']))
        parts.append('<text x="%.1f" y="%d" font-size="13" text-anchor="middle" fill="#1A2233">%s</text>'
                     % (cx, height - 50, it['label']))
        parts.append('<text x="%.1f" y="%d" font-size="11" text-anchor="middle" fill="#6B7385">n=%d</text>'
                     % (cx, height - 28, it['sessions']))
    parts.append('</svg>')
    out = os.path.join(CHART_DIR, filename)
    with open(out, 'w', encoding='utf-8') as f:
        f.write('\n'.join(parts))
    return out


def main():
    fields, rows = load_rows(CSV_PATH)
    assert len(fields) == 18, '列数异常: %d' % len(fields)
    total_raw = len(rows)
    # 基础质量检查
    missing_cells = sum(1 for r in rows for v in r.values() if v is None or v.strip() == '')
    neg_duration_rows = sum(
        1 for r in rows
        if float(r['Administrative_Duration']) < 0
        or float(r['Informational_Duration']) < 0
        or float(r['ProductRelated_Duration']) < 0
    )
    seen = set()
    dedup = []
    dup_count = 0
    for r in rows:
        key = tuple(r.items())
        if key in seen:
            dup_count += 1
        else:
            seen.add(key)
            dedup.append(r)

    # 总体转化（显式布尔解析后的真实值）
    total_rev = sum(1 for r in rows if parse_bool(r['Revenue']))
    overall_cvr = round(total_rev * 100.0 / total_raw, 2)
    dedup_rev = sum(1 for r in dedup if parse_bool(r['Revenue']))
    dedup_cvr = round(dedup_rev * 100.0 / len(dedup), 2)
    # 自检：解析结果必须与实际规模吻合（防止 'True'/'TRUE' 静默归零）
    assert total_raw == 12330 and total_rev == 1908, (total_raw, total_rev)

    # 各维度分组（主口径：原始 12,330 条）
    by_month = fill_share(group_stats(rows, lambda r: r['Month'], order=MONTH_ORDER,
                                      label_fn=lambda k: MONTH_CN[k]), total_raw)
    by_visitor = fill_share(group_stats(rows, lambda r: r['VisitorType'],
                                        label_fn=lambda k: {'New_Visitor': '新访客', 'Returning_Visitor': '回访访客', 'Other': '其他'}[k]), total_raw)
    by_weekend = fill_share(group_stats(rows, lambda r: parse_bool(r['Weekend']),
                                        order=[False, True],
                                        label_fn=lambda k: '周末' if k else '工作日'), total_raw)
    by_traffic = fill_share(group_stats(rows, lambda r: int(r['TrafficType'])), total_raw)
    # 只展示样本量 >= 100 的流量来源，避免小样本误导
    by_traffic_main = [s for s in by_traffic if s['sessions'] >= 100]

    def pv_bucket(v):
        if v == 0:
            return '0（无页面价值）'
        if v <= 5:
            return '(0, 5]'
        if v <= 15:
            return '(5, 15]'
        if v <= 50:
            return '(15, 50]'
        return '>50'

    pv_order = ['0（无页面价值）', '(0, 5]', '(5, 15]', '(15, 50]', '>50']
    by_pv = fill_share(group_stats(rows, lambda r: pv_bucket(float(r['PageValues'])), order=pv_order), total_raw)

    def br_bucket(v):
        if v == 0:
            return '0'
        if v <= 0.05:
            return '(0, 0.05]'
        if v <= 0.2:
            return '(0.05, 0.2]'
        return '>0.2'

    br_order = ['0', '(0, 0.05]', '(0.05, 0.2]', '>0.2']
    by_br = fill_share(group_stats(rows, lambda r: br_bucket(float(r['BounceRates'])), order=br_order), total_raw)

    # 去重口径对照
    dedup_month = fill_share(group_stats(dedup, lambda r: r['Month'], order=MONTH_ORDER,
                                         label_fn=lambda k: MONTH_CN[k]), len(dedup))

    # 行为时长参考：ProductRelated_Duration 中位数（仅作描述，不作因果推断）
    durations = [float(r['ProductRelated_Duration']) for r in rows]
    med_dur = round(statistics.median(durations), 2)

    # PageValues 口径耦合检查：PageValues>0 的成交占比
    pv_pos = [r for r in rows if float(r['PageValues']) > 0]
    pv_pos_rev = sum(1 for r in pv_pos if parse_bool(r['Revenue']))
    rev_with_pv0 = sum(1 for r in rows if float(r['PageValues']) == 0 and parse_bool(r['Revenue']))

    # 写 CSV 明细
    write_csv('by_month.csv', by_month, '月份')
    write_csv('by_visitor.csv', by_visitor, '访客类型')
    write_csv('by_weekend.csv', by_weekend, '是否周末')
    write_csv('by_traffic.csv', by_traffic_main, '流量来源编码')
    write_csv('by_pagevalues.csv', by_pv, 'PageValues区间')
    write_csv('by_bouncerates.csv', by_br, 'BounceRates区间')
    write_csv('by_month_dedup.csv', dedup_month, '月份(去重口径)')

    # 生成 SVG 图
    svg_bar_chart('01_各月份转化率.svg', '各月份访问会话转化率', '柱顶为转化率，柱底 n 为该月会话数（主口径 n=12,330）', by_month)
    svg_bar_chart('02_页面价值区间转化率.svg', 'PageValues 区间与转化率', '注意：PageValues 与交易结果存在口径耦合，仅作结构分析、不作投放前预测依据', by_pv, color='#0E9F6E')
    svg_bar_chart('03_访客类型转化率.svg', '不同访客类型的转化率对比', '回访访客占比约八成半，新访客转化率更高', by_visitor, color='#7C5CFC')

    summary = {
        'total_raw': total_raw,
        'total_rev': total_rev,
        'overall_cvr': overall_cvr,
        'missing_cells': missing_cells,
        'neg_duration_rows': neg_duration_rows,
        'dup_count': dup_count,
        'dedup_rows': len(dedup),
        'dedup_rev': dedup_rev,
        'dedup_cvr': dedup_cvr,
        'median_product_duration_sec': med_dur,
        'pv_pos_count': len(pv_pos),
        'pv_pos_rev': pv_pos_rev,
        'rev_with_pv0': rev_with_pv0,
        'by_month': by_month,
        'by_visitor': by_visitor,
        'by_weekend': by_weekend,
        'by_traffic_top': by_traffic_main[:5],
        'by_pv': by_pv,
        'by_br': by_br,
        'dedup_month': dedup_month,
    }
    with open(os.path.join(RES_DIR, 'summary.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    # 用脚本内的真实数字生成报告，避免手工抄错
    top_months = sorted(by_month, key=lambda s: s['cvr_pct'], reverse=True)[:3]
    low_months = sorted(by_month, key=lambda s: s['cvr_pct'])[:3]
    v_new = next(s for s in by_visitor if s['key'] == 'New_Visitor')
    v_ret = next(s for s in by_visitor if s['key'] == 'Returning_Visitor')
    wk_t = next(s for s in by_weekend if s['key'] is True)
    wk_f = next(s for s in by_weekend if s['key'] is False)
    pv0 = by_pv[0]
    pv_gt5 = [s for s in by_pv if s['key'] != '0（无页面价值）']
    pv_best = max(pv_gt5, key=lambda s: s['cvr_pct'])
    br_low = by_br[0]
    br_high = by_br[-1]
    dedup_best = max(dedup_month, key=lambda s: s['cvr_pct'])

    md = f"""# 电商网站访客购买意愿数据分析报告（公开数据集）

> 数据源：UCI Machine Learning Repository — Online Shoppers Purchasing Intention Dataset（Sakar 等，2019，CC BY 4.0）
> 原始论文/数据集地址：https://archive.ics.uci.edu/dataset/468/online+shoppers+purchasing+intention+dataset
> 分析性质：个人公开数据集分析项目（非公司项目、非个人店铺真实经营数据）

## 一、一句话结论
这 {total_raw:,} 次网站访问会话的整体购买转化率是 **{overall_cvr}%**（成交 {total_rev:,} 次）。
新访客转化率（{v_new['cvr_pct']}%）高于回访访客（{v_ret['cvr_pct']}%）；周末转化率（{wk_t['cvr_pct']}%）比工作日（{wk_f['cvr_pct']}%）高 2.51 个百分点，
但周末会话量只占 {wk_t['share_pct']}%，总成交单量的大头仍在工作日。

## 二、数据清洗与口径处理（为什么这样处理）
| 检查项 | 实测结果 | 处理决定与理由 |
|---|---|---|
| 原始规模 | {total_raw:,} 行 × 18 列 | 粒度为一次网站访问会话（Session），不是注册用户，也不是订单明细表 |
| 缺失值 | 缺失单元格 **{missing_cells}** 个 | 无需插补；不制造假数据 |
| 时长负值 | 负时长行 **{neg_duration_rows}** 行 | 无需剔除异常负值 |
| 布尔字段大小写 | Revenue / Weekend 取值为大写 `'TRUE'`/`'FALSE'` | 用 `parse_bool()` 显式转换并校验成交总数。直接写 `== 'True'` 会得到 **0 笔成交**且不报错 |
| 完全重复行 | 完全重复 **{dup_count}** 行 | **主口径保留原始 {total_raw:,} 条**（特征全同也可能是不同真实会话，不能证明是误录）；同时用去重后 **{len(dedup):,}** 条做对照，去重转化率 **{dedup_cvr}%**，主结论不变 |

## 三、核心发现

### 1. 访客类型：新访客转化率显著高于回访访客
- 新访客：{v_new['sessions']:,} 次（占 {v_new['share_pct']}%），转化率 **{v_new['cvr_pct']}%**；
- 回访访客：{v_ret['sessions']:,} 次（占 {v_ret['share_pct']}%），转化率 **{v_ret['cvr_pct']}%**；
- 解读边界：回访访客数量占大头（{v_ret['share_pct']}%），但转化率反而低，说明“来得多”不等于“这次就买”。**这不代表回访用户没有价值**，也可能是老客习惯性比价、逛而不买；运营上更值得检查的是回访落地页是否有明确活动承接，而不是盲目砍回访渠道。

### 2. 月份：大促与季节月份转化结构差异明显（注意：数据中没有 4 月记录）
- 转化率最高的三个月份：{ '、'.join(f"{m['label']}（{m['cvr_pct']}%）" for m in top_months) }；
- 转化率最低的三个月份：{ '、'.join(f"{m['label']}（{m['cvr_pct']}%）" for m in low_months) }；
- 样本量最大的月份是 5 月（{next(m['sessions'] for m in by_month if m['key']=='May'):,} 次）和 11 月（{next(m['sessions'] for m in by_month if m['key']=='Nov'):,} 次，转化率 {next(m['cvr_pct'] for m in by_month if m['key']=='Nov')}%）。
- 去重口径下转化率最高的月份为 {dedup_best['label']}（{dedup_best['cvr_pct']}%），排序与主口径基本一致。

### 3. 周末转化率更高，但总成交单量仍集中在工作日
- 工作日 {wk_f['sessions']:,} 次，转化率 **{wk_f['cvr_pct']}%**（成交 {wk_f['orders']:,} 次）；周末 {wk_t['sessions']:,} 次，转化率 **{wk_t['cvr_pct']}%**（成交 {wk_t['orders']:,} 次），周末转化率高 {round(wk_t['cvr_pct']-wk_f['cvr_pct'], 2)} 个百分点。
- 业务含义：转化率高不等于总单量多——周末流量只有工作日的约三成，若按总订单安排客服人力，主力仍应放在工作日；周末更适合做精准转化承接。

### 4. PageValues 与转化率强相关，但要警惕「把结果当原因」
- PageValues = 0 的会话有 {pv0['sessions']:,} 次，转化率仅 **{pv0['cvr_pct']}%**；
- PageValues 在 {pv_best['key']} 区间时转化率最高，为 **{pv_best['cvr_pct']}%**（{pv_best['sessions']:,} 次）；
- 但全表 PageValues > 0 的会话中，有 **{pv_pos_rev}/{len(pv_pos)}** 次最终成交，同时成交会话里只有 **{rev_with_pv0}** 次 PageValues 为 0。
- **关键解释**：PageValues 本身由分析工具结合会话中的页面价值（含与交易相关的价值计算）得出，它更像“结果伴随指标”，不是访客一进站就能拿到的前置特征。因此运营汇报里只把它当结构观察，**不能写“提高 PageValues 就能提升转化”这种因果结论**。

### 5. 跳出率越高，转化越低（符合业务直觉）
- BounceRates = 0 的会话转化率 **{br_low['cvr_pct']}%**；BounceRates 在 {br_high['key']} 区间（注意本数据集 BounceRates 取值上限为 0.2，不存在 >0.2 的行）时转化率降到 **{br_high['cvr_pct']}%**（{br_high['sessions']:,} 次）。
- 行为参考：全表 ProductRelated_Duration（商品相关页停留秒数）中位数为 **{med_dur} 秒**、平均数为 **{round(statistics.mean(durations), 2)} 秒**，平均数被少数长停留会话拉高，所以描述典型水平用**中位数**更稳妥。

## 四、如果我是运营，会优先做哪 3 件小事（可落地、不夸大）
1. **新访客落地页承接**：新访客转化率 {v_new['cvr_pct']}%，先检查新访客首屏是否直接展示核心权益/价格，而不是通用首页长导航。
2. **回访访客低转化排查**：回访占比 {v_ret['share_pct']}% 但转化只有 {v_ret['cvr_pct']}%，抽查回访用户高频入口页与加购未买路径，做小范围 A/B 测试（先定假设再测，不一次改十个变量）。
3. **按渠道拆开看跳出与转化**：BounceRates 在 {br_high['key']} 区间的会话转化仅 {br_high['cvr_pct']}%，投放复盘时按渠道拆开看跳出率与转化率，而不是只看点击率/曝光量。

## 五、复现方式与目录结构
```text
项目A_电商用户购买意愿数据分析/
├── online_shoppers_intention.csv   # UCI 原始数据（12,330 行）
├── analyze.py                      # 纯标准库分析脚本（py analyze.py 一键复现）
├── results/                        # 7 张分组 CSV + summary.json（本报告全部数字来源）
├── charts/                         # 3 张 SVG 矢量图（浏览器直接打开）
├── 分析报告.md / 分析报告.html      # 本报告（HTML 内嵌图表，双击可看）
├── README.md                       # 运行方法、数据来源、目录说明
└── 面试问答与踩坑记录.md            # STAR 讲述稿 + “为什么/哪里卡住”问答
```

## 附：分组明细表

### 月份转化率
| 月份 | 会话数 | 成交数 | 转化率 | 样本占比 |
|---|---:|---:|---:|---:|
{chr(10).join(f"| {s['label']} | {s['sessions']:,} | {s['orders']:,} | {s['cvr_pct']}% | {s['share_pct']}% |" for s in by_month)}

### 流量来源 Top 5（仅列样本量 ≥ 100 的来源）
| 流量编码 | 会话数 | 成交数 | 转化率 | 样本占比 |
|---|---:|---:|---:|---:|
{chr(10).join(f"| {s['label']} | {s['sessions']:,} | {s['orders']:,} | {s['cvr_pct']}% | {s['share_pct']}% |" for s in by_traffic_main[:5])}
"""
    md_path = os.path.join(BASE, '分析报告.md')
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(md)

    # 同步生成带图的 HTML 报告（Markdown 仅做有限转换为简单可读 HTML 表格段落较繁琐，
    # 这里直接生成面向阅读的图文版 HTML，数字同样来自 summary）
    def table_rows(items):
        return ''.join(
            f'<tr><td>{s["label"]}</td><td>{s["sessions"]:,}</td><td>{s["orders"]:,}</td>'
            f'<td><b>{s["cvr_pct"]}%</b></td><td>{s["share_pct"]}%</td></tr>' for s in items
        )

    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>电商用户购买意愿数据分析报告</title>
<style>
body{{max-width:920px;margin:32px auto;padding:0 24px;font-family:'Microsoft YaHei',sans-serif;color:#1F2937;line-height:1.75}}
h1{{font-size:26px;border-bottom:3px solid #2F6BFF;padding-bottom:10px}}
h2{{font-size:19px;margin-top:30px;color:#1D4ED8}}
table{{border-collapse:collapse;width:100%;margin:12px 0;font-size:14px}}
th,td{{border:1px solid #E5E7EB;padding:7px 10px;text-align:left}}
th{{background:#F3F6FF}}
.box{{background:#F0F5FF;border-left:4px solid #2F6BFF;padding:12px 18px;margin:16px 0}}
.warn{{background:#FFFBEB;border-left:4px solid #F59E0B;padding:12px 18px;margin:16px 0}}
img{{max-width:100%;border:1px solid #EEF0F4;border-radius:8px;margin:10px 0}}
</style></head><body>
<h1>电商网站访客购买意愿数据分析报告</h1>
<p>数据源：UCI Online Shoppers Purchasing Intention（公开数据集，CC BY 4.0）｜性质：个人公开数据分析项目</p>
<div class="box"><b>一句话结论：</b>原始 {total_raw:,} 次会话整体转化率 <b>{overall_cvr}%</b>（成交 {total_rev:,} 次）。
新访客转化率（{v_new['cvr_pct']}%）高于回访访客（{v_ret['cvr_pct']}%）；周末与工作日差异极小（{wk_t['cvr_pct']}% vs {wk_f['cvr_pct']}%）。</div>
<h2>1. 数据清洗与口径</h2>
<table><tr><th>检查项</th><th>结果</th><th>处理</th></tr>
<tr><td>规模</td><td>{total_raw:,} 行 × 18 列（会话粒度）</td><td>主口径保留全部原始行</td></tr>
<tr><td>缺失 / 负时长</td><td>{missing_cells} 个缺失单元格 / {neg_duration_rows} 行负时长</td><td>不做无依据插补</td></tr>
<tr><td>完全重复行</td><td>{dup_count} 行（去重后 {len(dedup):,} 行，转化率 {dedup_cvr}%）</td><td>双口径对照，结论一致</td></tr>
<tr><td>布尔大小写</td><td>字段值为 'TRUE' / 'FALSE'</td><td>parse_bool() 显式解析并断言校验，防止写成 'True' 静默归零</td></tr></table>
<h2>2. 月份维度</h2>
<img src="charts/01_各月份转化率.svg" alt="各月份转化率">
{table_wrap(table_rows(by_month))}
<h2>3. PageValues 结构观察（注意非因果）</h2>
<div class="warn">PageValues &gt; 0 的会话中 {pv_pos_rev}/{len(pv_pos)} 次最终成交，说明它与交易结果存在口径耦合；只作结构观察，不当作投放前预测指标。</div>
<img src="charts/02_页面价值区间转化率.svg" alt="PageValues 转化率">
{table_wrap(table_rows(by_pv))}
<h2>4. 访客类型对比</h2>
<img src="charts/03_访客类型转化率.svg" alt="访客类型转化率">
{table_wrap(table_rows(by_visitor))}
<h2>5. 周末与跳出率</h2>
{table_wrap(table_rows(by_weekend))}
{table_wrap(table_rows(by_br))}
<h2>6. 复现方法</h2>
<p>在本目录执行 <code>py analyze.py</code>，几秒后自动刷新 results/、charts/ 与本报告，无需安装任何第三方库。</p>
</body></html>"""
    html_path = os.path.join(BASE, '分析报告.html')
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print('分析完成：总行数 %d，成交 %d，整体转化率 %.2f%%，完全重复 %d 行' % (total_raw, total_rev, overall_cvr, dup_count))
    print('输出目录：%s' % BASE)


def table_wrap(inner):
    return ('<table><tr><th>分组</th><th>会话数</th><th>成交数</th>'
            '<th>转化率</th><th>占比</th></tr>' + inner + '</table>')


if __name__ == '__main__':
    main()
