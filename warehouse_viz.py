# -*- coding: utf-8 -*-
"""
warehouse_viz.py —— 仓库数字孪生视图（2D 俯视 / 3D 立体）
=========================================================
在真实仿真结果之上绘制仓库布局：收货月台 → 货架存储 → 拣选 → 打包 → 出库。
订单点位按周转周期着色，鼠标悬浮可查看订单明细。
"""

import pandas as pd
import plotly.graph_objects as go

# 仓库几何（单位：米）
W, H = 128, 72
RACKS = [(6, 17), (21, 32), (36, 47), (51, 62)]   # 4 条货架带的 y 范围
RACK_X0, RACK_X1 = 20, 76

ZONES = {
    "收货月台": dict(x0=2, y0=10, x1=14, y1=62, color="#FB7185",
                 fill="rgba(251,113,133,.10)", text="📥 收货月台"),
    "拣选工位": dict(x0=82, y0=38, x1=100, y1=64, color="#22D3EE",
                 fill="rgba(34,211,238,.10)", text="👷 拣选工位"),
    "打包工位": dict(x0=82, y0=6, x1=100, y1=32, color="#8B5CF6",
                 fill="rgba(139,92,246,.10)", text="📦 打包工位"),
    "出库道口": dict(x0=106, y0=20, x1=124, y1=52, color="#A3E635",
                 fill="rgba(163,230,53,.10)", text="📤 出库道口"),
}


def _empty(msg: str, height: int = 420) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=13, color="#8A97AB"))
    fig.update_layout(height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      xaxis=dict(visible=False), yaxis=dict(visible=False))
    return fig


def _order_points(df_order: pd.DataFrame) -> pd.DataFrame:
    """把订单映射到货架区内的固定点位（确定性布局）"""
    d = df_order.copy().reset_index(drop=True)
    n = len(d)
    idx = range(n)
    d["px"] = [RACK_X0 + 3 + ((i * 13) % (RACK_X1 - RACK_X0 - 6)) for i in idx]
    d["py"] = [sum(RACKS[i % 4]) / 2 + ((i * 7) % 8 - 4) * 0.85 for i in idx]
    return d


def _hover_text(d: pd.DataFrame) -> list:
    out = []
    for _, r in d.iterrows():
        out.append(
            f"<b>订单 #{int(r['order_id'])}</b><br>"
            f"到达 {r['arrive_time']:.1f} 分钟<br>"
            f"周转 {r['cycle_time']:.1f} 分钟<br>"
            f"等待 {r['pick_wait'] + r['amr_wait'] + r['pack_wait']:.1f} 分钟"
        )
    return out


def create_warehouse_2d(df_order: pd.DataFrame, df_queue: pd.DataFrame = None,
                        amr_num: int = 3, picker_num: int = 2,
                        pack_num: int = 1) -> go.Figure:
    if df_order is None or len(df_order) == 0:
        return _empty("暂无仿真结果，请先运行仿真")

    fig = go.Figure()

    # 地面
    fig.add_shape(type="rect", x0=0, y0=0, x1=W, y1=H,
                  line=dict(color="rgba(148,163,184,.35)", width=1.5),
                  fillcolor="rgba(15,23,42,.35)", layer="below")

    # 区域
    for name, z in ZONES.items():
        fig.add_shape(type="rect", x0=z["x0"], y0=z["y0"], x1=z["x1"], y1=z["y1"],
                      line=dict(color=z["color"], width=1, dash="dot"),
                      fillcolor=z["fill"], layer="below")
        fig.add_annotation(x=(z["x0"] + z["x1"]) / 2, y=z["y1"] + 3.4,
                           text=z["text"], showarrow=False,
                           font=dict(size=11.5, color=z["color"]))

    # 货架
    for y0, y1 in RACKS:
        fig.add_shape(type="rect", x0=RACK_X0, y0=y0, x1=RACK_X1, y1=y1,
                      line=dict(color="rgba(148,163,184,.28)", width=1),
                      fillcolor="rgba(148,163,184,.10)", layer="below")
        for x in range(RACK_X0 + 6, RACK_X1, 6):
            fig.add_shape(type="line", x0=x, y0=y0, x1=x, y1=y1,
                          line=dict(color="rgba(148,163,184,.16)", width=.8), layer="below")
    fig.add_annotation(x=(RACK_X0 + RACK_X1) / 2, y=RACKS[-1][1] + 3.4,
                       text="🗄 货架存储区 · 4 条巷道", showarrow=False,
                       font=dict(size=11.5, color="#AEBACD"))

    # 主通道
    fig.add_shape(type="rect", x0=RACK_X1, y0=0, x1=82, y1=H,
                  line=dict(color="rgba(34,211,238,.18)", width=1),
                  fillcolor="rgba(34,211,238,.04)", layer="below")
    fig.add_annotation(x=79, y=2.2, text="AMR 主通道", showarrow=False,
                       font=dict(size=10.5, color="rgba(34,211,238,.8)"))

    # 作业流向箭头
    arrows = [((14, 36), (19, 36)), ((76, 25), (81, 25)), ((76, 50), (81, 50)),
              ((100, 21), (105, 30)), ((100, 52), (105, 44))]
    for (x0, y0), (x1, y1) in arrows:
        fig.add_annotation(x=x1, y=y1, ax=x0, ay=y0, xref="x", yref="y",
                           axref="x", ayref="y", showarrow=True, arrowhead=2,
                           arrowsize=1, arrowwidth=1.2, arrowcolor="rgba(148,163,184,.45)",
                           text="")

    # 订单点
    d = _order_points(df_order)
    fig.add_trace(go.Scatter(
        x=d["px"], y=d["py"], mode="markers", name="订单",
        marker=dict(
            size=7.5, opacity=.9,
            color=d["cycle_time"], colorscale=[[0, "#22D3EE"], [.5, "#8B5CF6"], [1, "#FB7185"]],
            showscale=True,
            colorbar=dict(title=dict(text="周期<br>分钟", font=dict(size=10, color="#8A97AB")),
                          thickness=8, len=.55, x=1.01,
                          tickfont=dict(size=9, color="#8A97AB"),
                          outlinewidth=0),
            line=dict(color="rgba(5,8,15,.6)", width=.5),
        ),
        text=_hover_text(d), hoverinfo="text", hoverlabel=dict(bgcolor="#0B1220"),
    ))

    # AMR 机器人
    ys = [8 + i * (H - 18) / max(1, amr_num - 1) for i in range(amr_num)] if amr_num > 1 else [36]
    fig.add_trace(go.Scatter(
        x=[79] * amr_num, y=ys, mode="markers+text", name="AMR",
        marker=dict(symbol="diamond", size=13, color="#A3E635",
                    line=dict(color="rgba(5,8,15,.8)", width=1)),
        text=[f"AGV-{i+1}" for i in range(amr_num)], textposition="middle right",
        textfont=dict(size=9, color="rgba(163,230,53,.9)"),
        hovertemplate="AMR 执行搬运任务<extra></extra>",
    ))

    # 工位数量标记
    fig.add_annotation(x=91, y=35.5, text=f"{picker_num} 个拣选位 · {pack_num} 个打包位",
                       showarrow=False, font=dict(size=10, color="#6B7A90"))

    fig.update_layout(
        height=600,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=8, r=8, t=36, b=8),
        title=dict(text="仓库平面态势 · 点位颜色代表周转周期",
                   font=dict(size=14, color="#E7ECF5"), x=0),
        showlegend=False,
        hoverlabel=dict(bgcolor="#0B1220", bordercolor="rgba(148,163,184,.3)",
                        font=dict(size=12, color="#E7ECF5")),
        xaxis=dict(range=[-4, W + 8], showgrid=True, gridcolor="rgba(148,163,184,.06)",
                   zeroline=False, showticklabels=False, fixedrange=True),
        yaxis=dict(range=[-4, H + 6], showgrid=True, gridcolor="rgba(148,163,184,.06)",
                   zeroline=False, showticklabels=False, fixedrange=True,
                   scaleanchor="x", scaleratio=1),
    )
    return fig


def _box(x0, y0, x1, y1, z1, color, opacity=.3):
    return go.Mesh3d(
        x=[x0, x1, x1, x0, x0, x1, x1, x0],
        y=[y0, y0, y1, y1, y0, y0, y1, y1],
        z=[0, 0, 0, 0, z1, z1, z1, z1],
        color=color, opacity=opacity, flatshading=True, hoverinfo="skip", showlegend=False,
    )


def create_warehouse_3d(df_order: pd.DataFrame, df_queue: pd.DataFrame = None,
                        amr_num: int = 3, picker_num: int = 2,
                        pack_num: int = 1) -> go.Figure:
    if df_order is None or len(df_order) == 0:
        return _empty("暂无仿真结果，请先运行仿真", 520)

    fig = go.Figure()

    # 地面网格
    xs, ys = [], []
    for i in range(0, W + 1, 8):
        xs += [i, i, None]
        ys += [0, H, None]
    for j in range(0, H + 1, 8):
        xs += [0, W, None]
        ys += [j, j, None]
    fig.add_trace(go.Scatter3d(x=xs, y=ys, z=[0] * len(xs), mode="lines",
                               line=dict(color="rgba(148,163,184,.18)", width=1),
                               hoverinfo="skip", showlegend=False))

    # 区域体块
    colors = {"收货月台": "#FB7185", "拣选工位": "#22D3EE",
              "打包工位": "#8B5CF6", "出库道口": "#A3E635"}
    for name, z in ZONES.items():
        fig.add_trace(_box(z["x0"], z["y0"], z["x1"], z["y1"], 3, colors[name], .26))
        fig.add_trace(go.Scatter3d(
            x=[(z["x0"] + z["x1"]) / 2], y=[(z["y0"] + z["y1"]) / 2], z=[6.4],
            mode="text", text=[name], textfont=dict(size=11.5, color=colors[name]),
            hoverinfo="skip", showlegend=False,
        ))

    # 货架体块
    for y0, y1 in RACKS:
        fig.add_trace(_box(RACK_X0, y0, RACK_X1, y1, 9, "#94A3B8", .13))

    # 订单点
    d = _order_points(df_order)
    fig.add_trace(go.Scatter3d(
        x=d["px"], y=d["py"], z=[1.6] * len(d), mode="markers", name="订单",
        marker=dict(size=3.2, opacity=.9, color=d["cycle_time"],
                    colorscale=[[0, "#22D3EE"], [.5, "#8B5CF6"], [1, "#FB7185"]],
                    showscale=True,
                    colorbar=dict(title=dict(text="周期", font=dict(size=9, color="#8A97AB")),
                                  thickness=6, len=.5, x=1.0,
                                  tickfont=dict(size=8, color="#8A97AB"))),
        text=_hover_text(d), hoverinfo="text", hoverlabel=dict(bgcolor="#0B1220"),
    ))

    # AMR
    ys = [8 + i * (H - 18) / max(1, amr_num - 1) for i in range(amr_num)] if amr_num > 1 else [36]
    fig.add_trace(go.Scatter3d(
        x=[79] * amr_num, y=ys, z=[2.2] * amr_num, mode="markers", name="AMR",
        marker=dict(symbol="diamond", size=7, color="#A3E635"),
        hovertemplate="AMR 执行搬运任务<extra></extra>",
    ))

    fig.update_layout(
        height=640,
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=0, r=0, t=30, b=0),
        title=dict(text="仓库立体态势 · 拖拽旋转 / 滚轮缩放",
                   font=dict(size=14, color="#E7ECF5"), x=0),
        showlegend=False,
        scene=dict(
            bgcolor="rgba(0,0,0,0)",
            xaxis=dict(title="", showbackground=True, backgroundcolor="rgba(15,23,42,.4)",
                       gridcolor="rgba(148,163,184,.12)", zeroline=False,
                       tickfont=dict(size=9, color="#6B7A90")),
            yaxis=dict(title="", showbackground=True, backgroundcolor="rgba(15,23,42,.4)",
                       gridcolor="rgba(148,163,184,.12)", zeroline=False,
                       tickfont=dict(size=9, color="#6B7A90")),
            zaxis=dict(title="", showbackground=True, backgroundcolor="rgba(15,23,42,.4)",
                       gridcolor="rgba(148,163,184,.12)", zeroline=False,
                       range=[0, 20], tickfont=dict(size=9, color="#6B7A90")),
            camera=dict(eye=dict(x=1.35, y=-1.55, z=1.05), center=dict(x=0, y=0, z=0)),
            aspectratio=dict(x=1.65, y=1, z=.46),
        ),
    )
    return fig
