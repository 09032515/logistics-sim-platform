# -*- coding: utf-8 -*-
"""
report.py —— 自动仿真报告（打印级排版）
=======================================
生成自包含 HTML 报告：浅色印刷版式、KPI 卡片、图表网格、建议表与数据附录。
可直接用浏览器打开、打印或另存为 PDF。
"""

import html as html_lib
from datetime import datetime

import pandas as pd

KPI_CN = {
    "completed_orders": "完成订单数",
    "avg_cycle_time": "平均周转周期",
    "std_cycle_time": "周期标准差",
    "p50_cycle_time": "P50 周转周期",
    "p95_cycle_time": "P95 周转周期",
    "max_cycle_time": "最大周转周期",
    "throughput_per_hour": "吞吐量",
    "avg_pick_wait": "拣选平均等待",
    "avg_amr_wait": "AMR 平均等待",
    "avg_pack_wait": "打包平均等待",
    "utilization_picker": "拣选利用率",
    "utilization_amr": "AMR 利用率",
    "utilization_pack_station": "打包利用率",
    "avg_queue_picker": "拣选平均队列",
    "avg_queue_amr": "AMR 平均队列",
    "avg_queue_pack_station": "打包平均队列",
    "max_queue_picker": "拣选最大队列",
    "max_queue_amr": "AMR 最大队列",
    "max_queue_pack_station": "打包最大队列",
}

UNIT = {
    "completed_orders": "单", "throughput_per_hour": "件/时",
    "avg_cycle_time": "分钟", "p95_cycle_time": "分钟", "p50_cycle_time": "分钟",
    "max_cycle_time": "分钟", "std_cycle_time": "分钟",
}

_CSS = """
<style>
  * { box-sizing: border-box; }
  body {
    font-family: 'Inter','PingFang SC','Microsoft YaHei',system-ui,sans-serif;
    margin: 0; padding: 40px 24px 64px;
    background:
      radial-gradient(900px 380px at 90% -10%, rgba(99,102,241,.10), transparent 60%),
      radial-gradient(700px 340px at 0% 0%, rgba(8,145,178,.10), transparent 60%),
      #F5F7FB;
    color: #0F172A; -webkit-font-smoothing: antialiased;
  }
  .wrap { max-width: 1080px; margin: 0 auto; }
  .head { border-radius: 22px; padding: 34px 36px; color: #F8FAFC;
    background: linear-gradient(135deg, #0B1220 0%, #152238 55%, #1E293B 100%);
    position: relative; overflow: hidden; }
  .head::after { content:""; position:absolute; inset:0;
    background-image: linear-gradient(rgba(148,163,184,.08) 1px, transparent 1px),
                      linear-gradient(90deg, rgba(148,163,184,.08) 1px, transparent 1px);
    background-size: 40px 40px;
    mask-image: radial-gradient(500px 240px at 80% 0%, #000, transparent 75%); }
  .eyebrow { font-size: 11px; letter-spacing: .28em; color:#22D3EE; text-transform: uppercase; }
  .head h1 { font-size: 30px; margin: 12px 0 14px; font-weight: 650; letter-spacing: -.01em; }
  .meta { font-size: 12px; color: #93A2B8; line-height: 1.9; position: relative; }
  .meta b { color: #CBD5E1; font-weight: 500; }
  .section { margin-top: 34px; }
  .section-title { display:flex; align-items:center; gap: 10px; margin-bottom: 14px; }
  .section-title span.idx { font-size: 11px; color:#0891B2; border:1px solid #BAE6FD;
    border-radius: 6px; padding: 2px 8px; letter-spacing:.08em; }
  .section-title h2 { font-size: 17px; margin: 0; font-weight: 600; color:#0F172A; }
  .cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
  .card { background:#fff; border:1px solid #E6EBF3; border-radius: 15px; padding: 16px 18px;
    box-shadow: 0 8px 24px -20px rgba(15,23,42,.4); }
  .card .k { font-size: 11px; letter-spacing: .08em; text-transform: uppercase; color:#7C8AA0; }
  .card .v { font-size: 25px; font-weight: 650; margin-top: 8px; color:#0F172A;
    font-variant-numeric: tabular-nums; }
  .card .v small { font-size: 11px; color:#7C8AA0; font-weight: 400; margin-left: 4px; }
  .summary { background:#fff; border:1px solid #E6EBF3; border-radius: 16px; padding: 20px 24px;
    font-size: 13px; line-height: 1.95; color:#334155; }
  .summary b { color:#0F172A; }
  .summary .hl { color:#B45309; font-weight: 600; }
  .charts { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
  .chart { background:#fff; border:1px solid #E6EBF3; border-radius: 16px; padding: 8px 10px 4px;
    break-inside: avoid; }
  table { border-collapse: collapse; width: 100%; background:#fff; font-size: 12px;
    border:1px solid #E6EBF3; border-radius: 12px; overflow: hidden; }
  th, td { border-bottom:1px solid #EEF2F8; padding: 8px 12px; text-align: left; vertical-align: top; }
  th { background:#F8FAFD; color:#475569; font-weight: 600; font-size: 11.5px; }
  tr:last-child td { border-bottom: none; }
  .lv { display:inline-block; padding: 1px 8px; border-radius: 99px; font-size: 10.5px;
    border: 1px solid currentColor; }
  .lv-高 { color:#BE123C; } .lv-中 { color:#B45309; } .lv-低 { color:#15803D; }
  .muted { color:#7C8AA0; font-size: 11.5px; margin-top: 8px; }
  .foot { margin-top: 42px; padding-top: 16px; border-top: 1px solid #E2E8F0;
    display:flex; justify-content: space-between; font-size: 11px; color:#94A3B8; }
  @media print {
    body { background: #fff; padding: 0; }
    .head { border-radius: 0; }
    .section { break-inside: avoid; }
  }
</style>
"""


def _esc(v) -> str:
    return html_lib.escape(str(v))


def _fmt_value(key: str, v) -> str:
    if key.startswith("utilization_"):
        return f"{float(v) * 100:.1f}<small>%</small>"
    if key == "completed_orders":
        return f"{int(v):,}<small>单</small>"
    if key in UNIT:
        unit = f"<small>{UNIT[key]}</small>"
        return f"{float(v):,.1f}" + unit
    return f"{v}"


def _kpi_cards(kpi: dict) -> str:
    keys = ["completed_orders", "throughput_per_hour", "avg_cycle_time",
            "p95_cycle_time", "max_cycle_time", "utilization_picker"]
    cards = []
    for k in keys:
        if k not in kpi:
            continue
        cards.append(
            f'<div class="card"><div class="k">{_esc(KPI_CN.get(k, k))}</div>'
            f'<div class="v">{_fmt_value(k, kpi[k])}</div></div>'
        )
    return '<div class="cards">' + "".join(cards) + "</div>"


def _figs_html(figs: dict) -> str:
    chunks = []
    for i, (name, fig) in enumerate(figs.items()):
        if fig is None:
            continue
        try:
            html = fig.to_html(full_html=False,
                               include_plotlyjs=True if i == 0 else False,
                               config={"displayModeBar": False, "responsive": True})
            chunks.append(f'<div class="chart">{html}</div>')
        except Exception:
            continue
    return '<div class="charts">' + "".join(chunks) + "</div>"


def _advice_table(advice: pd.DataFrame) -> str:
    if advice is None or len(advice) == 0:
        return "<p class='muted'>本次运行未触发风险规则。</p>"
    rows = ""
    for _, r in advice.iterrows():
        lv = _esc(r.get("level", ""))
        rows += (
            f"<tr><td><span class='lv lv-{lv}'>{lv}</span></td>"
            f"<td><b>{_esc(r.get('title', ''))}</b><br><span class='muted'>{_esc(r.get('finding', ''))}</span></td>"
            f"<td>{_esc(r.get('action', ''))}</td></tr>"
        )
    return ("<table><tr><th style='width:64px'>等级</th><th style='width:44%'>结论与现状</th>"
            f"<th>建议动作</th></tr>{rows}</table>")


def _table(df: pd.DataFrame, max_rows: int = 120) -> str:
    if df is None or len(df) == 0:
        return "<p class='muted'>无数据</p>"
    d = df.head(max_rows)
    head = "".join(f"<th>{_esc(c)}</th>" for c in d.columns)
    body = "".join(
        "<tr>" + "".join(f"<td>{_esc(v)}</td>" for v in row) + "</tr>"
        for _, row in d.iterrows())
    note = (f"<p class='muted'>共 {len(df)} 行，此处展示前 {min(max_rows, len(df))} 行。</p>"
            if len(df) > max_rows else "")
    return f"<table><tr>{head}</tr>{body}</table>{note}"


def generate_html_report(title: str, kpi: dict, df_order: pd.DataFrame,
                         df_event: pd.DataFrame, df_queue: pd.DataFrame,
                         figs: dict, advice: pd.DataFrame = None,
                         meta: dict = None) -> str:
    meta = meta or {}
    bn = kpi.get("bottleneck", "")
    bn_cn = {"picker": "拣选", "amr": "AMR 搬运", "pack_station": "打包"}.get(bn, bn)

    summary = (
        f"本次仿真在 <b>{_esc(meta.get('仿真时长', '—'))}</b> 的作业窗口内完成 "
        f"<b>{kpi.get('completed_orders', 0)}</b> 单，平均周转周期 "
        f"<b>{kpi.get('avg_cycle_time', 0):.1f} 分钟</b>，P95 周转周期 "
        f"<b>{kpi.get('p95_cycle_time', 0):.1f} 分钟</b>，折算吞吐量 "
        f"<b>{kpi.get('throughput_per_hour', 0):.1f} 件/小时</b>。"
        f"三环节利用率分别为拣选 <b>{kpi.get('utilization_picker', 0) * 100:.0f}%</b>、"
        f"AMR <b>{kpi.get('utilization_amr', 0) * 100:.0f}%</b>、"
        f"打包 <b>{kpi.get('utilization_pack_station', 0) * 100:.0f}%</b>，"
        f"当前约束环节为 <span class='hl'>{_esc(bn_cn)}</span>。"
    )

    meta_line = "　·　".join(
        f"{_esc(k)}：<b>{_esc(v)}</b>" for k, v in meta.items())

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>{_esc(title)}</title>{_CSS}</head>
<body><div class="wrap">
  <div class="head">
    <div class="eyebrow">Logistics Simulation Report</div>
    <h1>{_esc(title)}</h1>
    <div class="meta">生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}<br>{meta_line}</div>
  </div>

  <div class="section">
    <div class="section-title"><span class="idx">01</span><h2>关键指标</h2></div>
    {_kpi_cards(kpi)}
  </div>

  <div class="section">
    <div class="section-title"><span class="idx">02</span><h2>执行摘要</h2></div>
    <div class="summary">{summary}</div>
  </div>

  <div class="section">
    <div class="section-title"><span class="idx">03</span><h2>过程图表</h2></div>
    {_figs_html(figs)}
  </div>

  <div class="section">
    <div class="section-title"><span class="idx">04</span><h2>决策建议</h2></div>
    {_advice_table(advice)}
  </div>

  <div class="section">
    <div class="section-title"><span class="idx">05</span><h2>数据附录 · 订单明细</h2></div>
    {_table(df_order)}
  </div>

  <div class="section">
    <div class="section-title"><span class="idx">06</span><h2>数据附录 · 事件日志</h2></div>
    {_table(df_event)}
  </div>

  <div class="foot"><span>NEXUS · 物流系统智能仿真决策中枢</span><span>SimPy 离散事件仿真</span></div>
</div></body></html>"""


# ==================== 本地测试 ====================
if __name__ == "__main__":
    from sim_core import run_one_simulation, simulation_to_dfs, compute_kpis
    from advisor import generate_advice, advice_to_dataframe
    import visualization as viz

    cfg = {"picker_num": 2, "pack_station_num": 1, "amr_num": 3,
           "sim_duration": 480, "time_model": "gamma", "time_cv": .3,
           "arrival_mode": "poisson", "arrival_rate": .8, "max_orders": 300}
    sim = run_one_simulation(cfg, seed=8)
    df_o, df_e, df_q = simulation_to_dfs(sim)
    kpi = compute_kpis(sim)
    adv = advice_to_dataframe(generate_advice(kpi, resources={}))

    figs = {
        "周期分布": viz.fig_cycle_hist(df_o, "light"),
        "周期趋势": viz.fig_cycle_trend(df_o, "light"),
        "环节构成": viz.fig_stage_decomp(df_o, "light"),
        "利用率": viz.fig_util_bars(kpi, "light"),
    }
    html_str = generate_html_report("物流仿真实验报告", kpi, df_o, df_e, df_q, figs, adv,
                                    meta={"仿真时长": "480 分钟"})
    assert "关键指标" in html_str
    print(f"ok report {len(html_str)} chars")
