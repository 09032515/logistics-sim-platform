# -*- coding: utf-8 -*-
"""
visualization.py —— 统一视觉图表库
==================================
所有图表共用一套设计语言：透明画布、细网格、渐变配色、中文标签。
支持 dark（网页）/ light（导出报告）两种模式。
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

FONT = "'Inter','HarmonyOS Sans SC','PingFang SC','Microsoft YaHei',sans-serif"

RES_NAMES = {"picker": "拣选人员", "amr": "AMR机器人", "pack_station": "打包工作台"}
STAGE_CN = {"picker": "拣选", "amr": "AMR搬运", "pack_station": "打包"}

METRIC_CN = {
    "avg_cycle_time": "平均周期",
    "p95_cycle_time": "P95周期",
    "throughput_per_hour": "吞吐量",
    "avg_pick_wait": "拣选等待",
    "avg_amr_wait": "AMR等待",
    "avg_pack_wait": "打包等待",
    "max_queue_picker": "拣选队列",
    "max_queue_amr": "AMR队列",
    "max_queue_pack_station": "打包队列",
    "completed_orders": "完成订单",
}

PALETTES = {
    "dark": {
        "picker": "#22D3EE", "amr": "#8B5CF6", "pack": "#A3E635",
        "grid": "rgba(148,163,184,.10)", "text": "#8A97AB", "title": "#E7ECF5",
        "paper": "rgba(0,0,0,0)", "axis": "rgba(148,163,184,.18)", "ref": "#FB7185",
        "bar_text": "#E7ECF5", "scale": [[0, "#0EA5E9"], [.5, "#8B5CF6"], [1, "#FB7185"]],
    },
    "light": {
        "picker": "#0891B2", "amr": "#7C3AED", "pack": "#4D7C0F",
        "grid": "rgba(15,23,42,.08)", "text": "#64748B", "title": "#0F172A",
        "paper": "#FFFFFF", "axis": "rgba(15,23,42,.15)", "ref": "#E11D48",
        "bar_text": "#0F172A", "scale": [[0, "#0284C7"], [.5, "#7C3AED"], [1, "#E11D48"]],
    },
}


def _pal(mode: str) -> dict:
    return PALETTES["light" if mode == "light" else "dark"]


def _stage_color(stage: str, p: dict) -> str:
    return {"picker": p["picker"], "amr": p["amr"], "pack_station": p["pack"]}[stage]


def _rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


def _empty(msg: str = "暂无数据", mode: str = "dark") -> go.Figure:
    p = _pal(mode)
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=13, color=p["text"]))
    fig.update_layout(height=300)
    _style(fig, "", 300, mode, legend=False)
    return fig


def _style(fig, title: str, height: int, mode: str = "dark",
           x: str = None, y: str = None, legend: bool = True,
           margin: dict = None, left: int = 58):
    p = _pal(mode)
    fig.update_layout(
        title=dict(text=title, font=dict(size=14, color=p["title"], family=FONT),
                   x=0, xanchor="left", y=0.97, yanchor="top"),
        paper_bgcolor=p["paper"],
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=11.5, color=p["text"]),
        height=height,
        margin=margin or dict(l=left, r=24, t=52 if title else 16, b=52 if legend else 10),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="top", y=-0.18, x=0,
                    bgcolor="rgba(0,0,0,0)", font=dict(size=10.5, color=p["text"]),
                    itemsizing="constant"),
        hoverlabel=dict(bgcolor="#0B1220" if mode != "light" else "#FFFFFF",
                        bordercolor=p["axis"],
                        font=dict(family=FONT, color=p["title"], size=12)),
        bargap=0.35,
    )
    for ax in ("xaxis", "yaxis"):
        fig.update_layout(**{ax: dict(
            showgrid=True, gridcolor=p["grid"], zeroline=False,
            linecolor=p["axis"], tickfont=dict(size=10.5, color=p["text"]),
            title=dict(font=dict(size=11, color=p["text"])),
        )})
    if x:
        fig.update_xaxes(title_text=x)
    if y:
        fig.update_yaxes(title_text=y)
    return fig


# ==================== 1. 周期趋势 ====================
def fig_cycle_trend(df_order: pd.DataFrame, mode: str = "dark") -> go.Figure:
    if df_order is None or len(df_order) == 0:
        return _empty("运行仿真后展示周期走势", mode)
    p = _pal(mode)
    d = df_order.copy()
    d["done"] = d["arrive_time"] + d["cycle_time"]
    d = d.sort_values("done")
    mean = d["cycle_time"].mean()
    window = max(3, len(d) // 30)
    smooth = d["cycle_time"].rolling(window, min_periods=1).mean()

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=d["done"], y=d["cycle_time"], mode="markers", name="单笔订单",
        marker=dict(size=4.5, color=p["picker"], opacity=.38),
        hovertemplate="完成于 %{x:.1f} 分钟<br>周期 %{y:.1f} 分钟<extra></extra>",
        showlegend=False,
    ))
    fig.add_trace(go.Scatter(
        x=d["done"], y=smooth, mode="lines", name="滚动均值",
        line=dict(color=p["picker"], width=2.6, shape="spline", smoothing=.6),
        fill="tozeroy", fillcolor=_rgba(p["picker"], .10),
        hovertemplate="完成于 %{x:.1f} 分钟<br>滚动均值 %{y:.1f} 分钟<extra></extra>",
        showlegend=False,
    ))
    fig.add_hline(y=mean, line=dict(color=p["ref"], width=1, dash="dot"),
                  annotation_text=f"均值 {mean:.1f} 分钟",
                  annotation_position="top right",
                  annotation_font=dict(size=10, color=p["ref"]))
    _style(fig, "履约周期走势", 320, mode, x="仿真时间（分钟）", y="周转周期（分钟）", legend=False)
    fig.update_yaxes(rangemode="tozero")
    return fig


# ==================== 2. 周期分布 ====================
def fig_cycle_hist(df_order: pd.DataFrame, mode: str = "dark") -> go.Figure:
    if df_order is None or len(df_order) == 0:
        return _empty("运行仿真后展示周期分布", mode)
    p = _pal(mode)
    fig = go.Figure(go.Histogram(
        x=df_order["cycle_time"], nbinsx=26,
        marker=dict(color=p["picker"], opacity=.82,
                    line=dict(color="rgba(255,255,255,.08)", width=.6)),
        hovertemplate="周期 %{x:.1f} 分钟<br>订单 %{y} 单<extra></extra>",
    ))
    p95 = df_order["cycle_time"].quantile(.95)
    fig.add_vline(x=p95, line=dict(color=p["ref"], width=1, dash="dash"),
                  annotation_text=f"P95 {p95:.1f}", annotation_position="top",
                  annotation_font=dict(size=10, color=p["ref"]))
    _style(fig, "周期分布直方图", 320, mode, x="周转周期（分钟）", y="订单数", legend=False)
    return fig


# ==================== 3. 环节构成 ====================
def fig_stage_decomp(df_order: pd.DataFrame, mode: str = "dark") -> go.Figure:
    """横向堆叠：每个环节的平均等待 vs 平均作业"""
    if df_order is None or len(df_order) == 0:
        return _empty("运行仿真后展示环节耗时构成", mode)
    p = _pal(mode)
    stages = ["picker", "amr", "pack_station"]
    prefix = {"picker": "pick", "amr": "amr", "pack_station": "pack"}
    waits = [df_order[f"{prefix[s]}_wait"].mean() for s in stages]
    works = [df_order[f"{prefix[s]}_time"].mean() for s in stages]
    labels = [STAGE_CN[s] for s in stages]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=labels, x=works, orientation="h", name="作业时间",
        marker=dict(color=[_stage_color(s, p) for s in stages], opacity=.92,
                    line=dict(color="rgba(255,255,255,.1)", width=.5)),
        text=[f"{v:.1f}" for v in works], textposition="inside",
        insidetextfont=dict(color="#04101F" if mode == "dark" else "#FFFFFF", size=10.5),
        hovertemplate="%{y} 作业 %{x:.2f} 分钟<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        y=labels, x=waits, orientation="h", name="排队等待",
        marker=dict(color="rgba(251,113,133,.55)",
                    line=dict(color="rgba(251,113,133,.9)", width=.6)),
        text=[f"等待 {v:.1f}" for v in waits], textposition="outside",
        textfont=dict(size=10, color=p["text"]),
        hovertemplate="%{y} 等待 %{x:.2f} 分钟<extra></extra>",
    ))
    _style(fig, "周转周期构成 · 等待 vs 作业", 330, mode, x="分钟", legend=True, left=78)
    fig.update_layout(barmode="stack")
    fig.update_yaxes(autorange="reversed")
    return fig


# ==================== 4. 利用率 ====================
def fig_util_bars(kpi: dict, mode: str = "dark") -> go.Figure:
    if not kpi:
        return _empty("暂无利用率数据", mode)
    p = _pal(mode)
    stages = ["picker", "amr", "pack_station"]
    vals = [kpi.get(f"utilization_{s}", 0.0) for s in stages]
    labels = [RES_NAMES[s] for s in stages]

    fig = go.Figure(go.Bar(
        y=labels, x=vals, orientation="h",
        marker=dict(color=[_stage_color(s, p) for s in stages], opacity=.9,
                    line=dict(color="rgba(255,255,255,.12)", width=.5)),
        text=[f"{v*100:.1f}%" for v in vals], textposition="outside",
        textfont=dict(size=11, color=p["title"]),
        hovertemplate="%{y} 利用率 %{x:.1%}<extra></extra>",
    ))
    fig.add_vline(x=.85, line=dict(color=p["ref"], width=1, dash="dot"),
                  annotation_text="85% 警戒", annotation_position="top",
                  annotation_font=dict(size=10, color=p["ref"]))
    _style(fig, "资源利用率", 300, mode, x="利用率", legend=False, left=96)
    fig.update_xaxes(tickformat=".0%", range=[0, 1.15])
    fig.update_yaxes(autorange="reversed")
    return fig


# ==================== 5. 队列时序 ====================
def fig_queue(df_queue: pd.DataFrame, mode: str = "dark") -> go.Figure:
    if df_queue is None or len(df_queue) == 0:
        return _empty("运行仿真后展示排队变化", mode)
    p = _pal(mode)
    fig = go.Figure()
    for stage in ("picker", "amr", "pack_station"):
        part = df_queue[df_queue["resource"] == stage].sort_values("time")
        if len(part) == 0:
            continue
        smooth = part["queue_length"].rolling(7, min_periods=1).mean()
        color = _stage_color(stage, p)
        fig.add_trace(go.Scatter(
            x=part["time"], y=part["queue_length"], mode="lines",
            line=dict(color=color, width=1, shape="spline", smoothing=.5),
            opacity=.18, hoverinfo="skip", showlegend=False,
        ))
        fig.add_trace(go.Scatter(
            x=part["time"], y=smooth, mode="lines", name=RES_NAMES[stage],
            line=dict(color=color, width=2.2, shape="spline", smoothing=.6),
            hovertemplate="%{x:.0f} 分钟 · 排队 %{y:.1f} 单<extra>" + RES_NAMES[stage] + "</extra>",
        ))
    _style(fig, "排队长度变化", 320, mode, x="仿真时间（分钟）", y="排队订单数")
    fig.update_yaxes(rangemode="tozero")
    return fig


# ==================== 6. 吞吐量 ====================
def fig_throughput(df_order: pd.DataFrame, mode: str = "dark",
                   interval: float = 30) -> go.Figure:
    if df_order is None or len(df_order) == 0:
        return _empty("运行仿真后展示吞吐节律", mode)
    p = _pal(mode)
    d = df_order.copy()
    d["done"] = d["arrive_time"] + d["cycle_time"]
    d["bucket"] = (d["done"] // interval) * interval
    counts = d.groupby("bucket").size().reset_index(name="n")

    fig = go.Figure(go.Bar(
        x=counts["bucket"], y=counts["n"],
        marker=dict(color=counts["n"], colorscale=p["scale"], showscale=False,
                    line=dict(color="rgba(255,255,255,.06)", width=.5)),
        hovertemplate="仿真 %{x:.0f} 分钟起 · 完成 %{y} 单<extra></extra>",
    ))
    _style(fig, f"履约节律 · 每 {int(interval)} 分钟完成量", 300, mode,
           x="仿真时间（分钟）", y="完成订单数", legend=False)
    return fig


# ==================== 7. 瓶颈雷达 ====================
def fig_bottleneck_radar(kpi: dict, mode: str = "dark") -> go.Figure:
    if not kpi:
        return _empty("暂无瓶颈数据", mode)
    p = _pal(mode)
    stages = ["picker", "amr", "pack_station"]
    waits = {"picker": kpi.get("avg_pick_wait", 0), "amr": kpi.get("avg_amr_wait", 0),
             "pack_station": kpi.get("avg_pack_wait", 0)}
    max_wait = max(max(waits.values()), 1e-6)
    max_q = max([kpi.get(f"max_queue_{s}", 0) for s in stages] + [1e-6])

    fig = go.Figure()
    for s in stages:
        r = [kpi.get(f"utilization_{s}", 0.0),
             waits[s] / max_wait,
             kpi.get(f"max_queue_{s}", 0) / max_q]
        color = _stage_color(s, p)
        fig.add_trace(go.Scatterpolar(
            r=r + [r[0]], theta=["利用率", "相对等待", "相对队列", "利用率"],
            fill="toself", name=STAGE_CN[s],
            line=dict(color=color, width=2),
            fillcolor=_rgba(color, .12),
        ))
    fig.update_layout(
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(range=[0, 1], showticklabels=False, gridcolor=p["grid"],
                            linecolor=p["axis"]),
            angularaxis=dict(gridcolor=p["grid"], linecolor=p["axis"],
                             tickfont=dict(size=11, color=p["text"])),
        ),
    )
    _style(fig, "瓶颈三维诊断", 340, mode, legend=True)
    fig.update_layout(margin=dict(l=34, r=34, t=52, b=64))
    return fig


# ==================== 8. 瓶颈得分 ====================
def fig_bottleneck_scores(score_df: pd.DataFrame, mode: str = "dark") -> go.Figure:
    if score_df is None or len(score_df) == 0:
        return _empty("暂无瓶颈得分", mode)
    p = _pal(mode)
    d = score_df.sort_values("瓶颈得分")
    colors = ["#FB7185" if v else p["picker"] for v in
              (d["是否瓶颈"].astype(str).str.contains("瓶颈") if "是否瓶颈" in d else [False] * len(d))]
    fig = go.Figure(go.Bar(
        y=d["环节"], x=d["瓶颈得分"], orientation="h",
        marker=dict(color=colors, opacity=.9, line=dict(color="rgba(255,255,255,.12)", width=.5)),
        text=[f"{v:.2f}" for v in d["瓶颈得分"]], textposition="outside",
        textfont=dict(size=11, color=p["title"]),
        hovertemplate="%{y} 瓶颈得分 %{x:.3f}<extra></extra>",
    ))
    _style(fig, "环节瓶颈得分（0–1，越高越吃紧）", 300, mode, x="得分", legend=False, left=78)
    fig.update_xaxes(range=[0, 1.05])
    fig.update_yaxes(autorange="reversed")
    return fig


# ==================== 9. 批量仿真置信区间 ====================
def fig_batch_ci(df_summary: pd.DataFrame, metric: str = "avg_cycle_time",
                 mode: str = "dark") -> go.Figure:
    if df_summary is None or len(df_summary) == 0:
        return _empty("暂无批量统计", mode)
    p = _pal(mode)
    row = df_summary[df_summary["指标"] == metric]
    if row.empty:
        return _empty("暂无该指标", mode)
    r = row.iloc[0]
    mean, lo, hi = float(r["均值"]), float(r["95%CI下限"]), float(r["95%CI上限"])
    fig = go.Figure(go.Bar(
        x=["均值"], y=[mean], width=.42,
        marker=dict(color=p["picker"], opacity=.9),
        error_y=dict(type="data", symmetric=False,
                     array=[hi - mean], arrayminus=[mean - lo],
                     color=p["ref"], thickness=1.6, width=12),
        text=[f"{mean:.2f}"], textposition="outside",
        textfont=dict(size=13, color=p["title"]),
    ))
    _style(fig, f"{METRIC_CN.get(metric, metric)} · 95% 置信区间", 300, mode, legend=False)
    fig.update_yaxes(range=[max(0, lo * .82), hi * 1.12])
    return fig


# ==================== 10. 多方案对比 ====================
def fig_scenario_bars(df: pd.DataFrame, metrics=("avg_cycle_time", "p95_cycle_time"),
                      mode: str = "dark") -> go.Figure:
    if df is None or len(df) == 0:
        return _empty("暂无方案对比", mode)
    p = _pal(mode)
    palette = [p["picker"], p["amr"], p["pack"], "#FBBF24", "#FB7185"]
    fig = go.Figure()
    for i, m in enumerate(metrics):
        if m not in df.columns:
            continue
        fig.add_trace(go.Bar(
            name=METRIC_CN.get(m, m), x=list(df.index), y=pd.to_numeric(df[m], errors="coerce"),
            marker=dict(color=palette[i % len(palette)], opacity=.9,
                        line=dict(color="rgba(255,255,255,.08)", width=.5)),
            hovertemplate="%{x}<br>" + METRIC_CN.get(m, m) + " %{y:.2f}<extra></extra>",
        ))
    _style(fig, "方案 KPI 横向对照", 340, mode, legend=True)
    fig.update_layout(barmode="group")
    fig.update_xaxes(tickangle=-12)
    return fig


# ==================== 11. 方案雷达 ====================
def fig_scenario_radar(df: pd.DataFrame, mode: str = "dark") -> go.Figure:
    if df is None or len(df) == 0:
        return _empty("暂无方案对比", mode)
    p = _pal(mode)
    cols = [c for c in ("throughput_per_hour", "avg_cycle_time", "p95_cycle_time",
                        "avg_pick_wait", "avg_amr_wait", "avg_pack_wait") if c in df.columns]
    if not cols:
        return _empty("指标不足", mode)
    higher_better = {"throughput_per_hour"}
    norm = pd.DataFrame(index=df.index)
    for c in cols:
        v = pd.to_numeric(df[c], errors="coerce")
        vmin, vmax = v.min(), v.max()
        if vmax - vmin < 1e-9:
            norm[c] = .5
        elif c in higher_better:
            norm[c] = (v - vmin) / (vmax - vmin)
        else:
            norm[c] = (vmax - v) / (vmax - vmin)
    palette = ["#22D3EE", "#8B5CF6", "#A3E635", "#FBBF24", "#FB7185"]
    fig = go.Figure()
    for i, name in enumerate(norm.index):
        fig.add_trace(go.Scatterpolar(
            r=norm.loc[name].tolist() + [norm.loc[name].iloc[0]],
            theta=[METRIC_CN.get(c, c) for c in cols] + [METRIC_CN.get(cols[0], cols[0])],
            fill="toself", name=str(name),
            line=dict(color=palette[i % len(palette)], width=2),
            opacity=.7,
        ))
    fig.update_layout(polar=dict(
        bgcolor="rgba(0,0,0,0)",
        radialaxis=dict(range=[0, 1], showticklabels=False, gridcolor=p["grid"], linecolor=p["axis"]),
        angularaxis=dict(gridcolor=p["grid"], linecolor=p["axis"],
                         tickfont=dict(size=10.5, color=p["text"])),
    ))
    _style(fig, "综合能力雷达（归一化，越外越好）", 360, mode)
    fig.update_layout(margin=dict(l=40, r=40, t=52, b=64))
    return fig


# ==================== 12. 敏感性曲线 ====================
def fig_sensitivity(df: pd.DataFrame, metric: str = "avg_cycle_time",
                    param_name: str = "资源数量", inflection: int = None,
                    mode: str = "dark", metric_label: str = None) -> go.Figure:
    if df is None or len(df) == 0 or metric not in df.columns:
        return _empty("暂无敏感性数据", mode)
    p = _pal(mode)
    label = metric_label or METRIC_CN.get(metric, metric)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["value"], y=df[metric], mode="lines+markers",
        line=dict(color=p["picker"], width=2.6, shape="spline", smoothing=.5),
        marker=dict(size=8, color=p["picker"], line=dict(color="#04101F", width=1.5)),
        hovertemplate=f"{param_name} %{{x}}<br>{label} %{{y:.2f}}<extra></extra>",
        name="扫描结果",
    ))
    if inflection is not None and len(df[df["value"] == inflection]) > 0:
        y = float(df.loc[df["value"] == inflection, metric].iloc[0])
        fig.add_trace(go.Scatter(
            x=[inflection], y=[y], mode="markers", name="收益拐点",
            marker=dict(size=15, color=p["ref"], symbol="circle-open", line=dict(width=2)),
        ))
    _style(fig, f"{label} 随 {param_name} 的变化", 330, mode,
           x=param_name, y=label)
    return fig


# ==================== 13. 龙卷风图 ====================
def fig_tornado(df: pd.DataFrame, mode: str = "dark") -> go.Figure:
    if df is None or len(df) == 0:
        return _empty("暂无龙卷风数据", mode)
    p = _pal(mode)
    d = df.sort_values("影响幅度")
    labels = [STAGE_CN.get(r, r) for r in d["资源"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=labels, x=d["减1"] - d["基准"], orientation="h", name="−1 单位",
        marker=dict(color="rgba(34,211,238,.75)"),
        hovertemplate="%{y} 减1后周期 %{customdata:.2f} 分钟<extra></extra>",
        customdata=d["减1"],
    ))
    fig.add_trace(go.Bar(
        y=labels, x=d["加1"] - d["基准"], orientation="h", name="+1 单位",
        marker=dict(color="rgba(251,113,133,.75)"),
        hovertemplate="%{y} 加1后周期 %{customdata:.2f} 分钟<extra></extra>",
        customdata=d["加1"],
    ))
    fig.add_vline(x=0, line=dict(color=p["axis"], width=1))
    _style(fig, "参数敏感度 · 增减 1 单位对平均周期的影响", 320, mode,
           x="周期变化（分钟）", left=78)
    fig.update_layout(barmode="relative")
    return fig


# ==================== 14. 产能结构 ====================
def fig_capacity(df_cap: pd.DataFrame, mode: str = "dark") -> go.Figure:
    if df_cap is None or len(df_cap) == 0:
        return _empty("暂无产能数据", mode)
    p = _pal(mode)
    fig = go.Figure(go.Bar(
        y=df_cap["环节"], x=df_cap["环节产能(件/班次)"], orientation="h",
        marker=dict(color=[p["picker"], p["amr"], p["pack"]], opacity=.9),
        text=[f"{v:,.0f}" for v in df_cap["环节产能(件/班次)"]], textposition="outside",
        textfont=dict(size=11, color=p["title"]),
        hovertemplate="%{y} 产能 %{x:,.0f} 件/班次<extra></extra>",
    ))
    _style(fig, "各环节产能 · 木桶短板决定系统上限", 300, mode, x="件/班次", legend=False, left=78)
    fig.update_yaxes(autorange="reversed")
    return fig


# ==================== 15. 配置测算对比 ====================
def fig_config_compare(df_req: pd.DataFrame, mode: str = "dark") -> go.Figure:
    if df_req is None or len(df_req) == 0:
        return _empty("暂无测算结果", mode)
    p = _pal(mode)
    colors = [p["picker"], p["amr"], p["pack"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df_req["环节"], y=df_req["理论需求量"], name="理论需求",
        marker=dict(color="rgba(148,163,184,.25)"),
        hovertemplate="%{x} 理论需求 %{y:.2f}<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        x=df_req["环节"], y=df_req["建议配置"], name="建议配置",
        marker=dict(color=colors, opacity=.92),
        text=df_req["建议配置"], textposition="outside",
        textfont=dict(size=11, color=p["title"]),
        hovertemplate="%{x} 建议配置 %{y} 个<extra></extra>",
    ))
    _style(fig, "理论需求 vs 建议配置", 300, mode, legend=True)
    fig.update_layout(barmode="group")
    return fig


# ==================== 本地测试 ====================
if __name__ == "__main__":
    from sim_core import run_one_simulation, simulation_to_dfs, compute_kpis

    cfg = {"picker_num": 2, "pack_station_num": 1, "amr_num": 3,
           "sim_duration": 480, "time_model": "gamma", "time_cv": .3,
           "arrival_mode": "poisson", "arrival_rate": .8, "max_orders": 500}
    sim = run_one_simulation(cfg, seed=7)
    df_o, df_e, df_q = simulation_to_dfs(sim)
    kpi = compute_kpis(sim)
    figs = [
        fig_cycle_trend(df_o), fig_cycle_hist(df_o), fig_stage_decomp(df_o),
        fig_util_bars(kpi), fig_queue(df_q), fig_throughput(df_o),
        fig_bottleneck_radar(kpi),
        fig_cycle_trend(df_o, "light"), fig_stage_decomp(df_o, "light"),
    ]
    print(f"ok {len(figs)} charts")
