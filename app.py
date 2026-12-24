# -*- coding: utf-8 -*-
"""
app.py —— NEXUS · 物流系统智能仿真决策中枢
==========================================
六个模块：驾驶舱 / 智能配置 / 仿真运行 / 瓶颈诊断 / 压力测试 / 报告中心。
侧边栏参数与仿真结果实时联动，任何改动都会立即反映到全站指标与图表。
"""

import streamlit as st

import advisor
import bottleneck_detect as bn_mod
import calculator
import data_io
import report as report_mod
import scenario as scenario_mod
import sensitivity as sens_mod
import stress as stress_mod
import theme
import visualization as viz
import warehouse_viz
from sim_core import (compute_kpis, run_batch_simulation, run_one_simulation,
                      simulation_to_dfs)

st.set_page_config(
    page_title="NEXUS · 物流仿真决策中枢",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)
theme.inject()
theme.register_plotly()

# ==================== 常量 ====================
RES_CN = {"picker": "拣选", "amr": "AMR 搬运", "pack_station": "打包"}
MODEL_CN = {"gamma": "Gamma 随机", "fixed": "确定性", "empirical": "经验分布"}
ARRIVAL_CN = {"poisson": "泊松到达", "fixed_list": "固定时刻"}

NAV = [
    ("dashboard", "▦　驾驶舱"),
    ("config", "◈　智能配置"),
    ("simulate", "▶　仿真运行"),
    ("diagnose", "◎　瓶颈诊断"),
    ("stress", "◭　压力测试"),
    ("report", "▤　报告中心"),
]

DEFAULTS = {
    "page": "dashboard",
    "res_picker": 3, "res_amr": 3, "res_pack": 2,
    "sim_minutes": 480,
    "time_model": "gamma",
    "pick_t": 5.0, "trans_t": 2.0, "pack_t": 3.0, "cv": 0.3, "cross": 0,
    "arrival_mode": "poisson",
    "arrival_rate": 0.5,
    "arrival_text": "0,2,5,8,12,15,20,22,28,33,40,47,55",
    "demand_mult": 1.0,
    "max_orders": 3000,
    "seed": 42,
    "sla": 30.0,
    "wh_view": "2D 俯视平面",
    "goods_target": 240,
    "work_minutes": 480,
    "target_util": 0.85,
    "safety": 1.0,
    "batch_on": False,
    "batch_n": 8,
    "cmp_on": False,
    "cmp_n": 5,
    "sens_on": True,
    "sens_runs": 2,
    "tornado_on": False,
    "stress_on": False,
    "stress_runs": 3,
    "report_html": None,
}
for _k, _v in DEFAULTS.items():
    st.session_state.setdefault(_k, _v)

PRESETS = {
    "平稳运营": dict(res_picker=2, res_amr=3, res_pack=1, arrival_rate=0.8),
    "大促高峰": dict(res_picker=3, res_amr=6, res_pack=2, arrival_rate=1.7),
    "人手紧张": dict(res_picker=1, res_amr=3, res_pack=1, arrival_rate=0.9),
    "均衡冗余": dict(res_picker=4, res_amr=5, res_pack=3, arrival_rate=0.8),
}


# ==================== 数据计算 ====================
@st.cache_data(show_spinner=False, max_entries=12)
def _simulate(cfg: tuple, seed: int, arrivals: tuple):
    settings = dict(cfg)
    sim = run_one_simulation(settings, order_arrival_list=list(arrivals), seed=int(seed))
    return simulation_to_dfs(sim), compute_kpis(sim)


@st.cache_data(show_spinner=False, max_entries=6)
def _batch(cfg: tuple, seed: int, arrivals: tuple, n: int):
    return run_batch_simulation(dict(cfg), n_runs=int(n),
                                order_arrival_list=list(arrivals), seed=int(seed))


@st.cache_data(show_spinner=False, max_entries=6)
def _compare(cfg: tuple, seed: int, arrivals: tuple, names: tuple, n: int):
    return scenario_mod.run_scenario_comparison(
        list(names), dict(cfg), n_runs=int(n), seed=int(seed),
        order_arrival_list=list(arrivals))


@st.cache_data(show_spinner=False, max_entries=6)
def _sensitivity(cfg: tuple, seed: int, arrivals: tuple, res_key: str,
                 values: tuple, n: int):
    return sens_mod.run_sensitivity_scan(
        res_key, list(values), dict(cfg), n_runs=int(n), seed=int(seed),
        order_arrival_list=list(arrivals))


@st.cache_data(show_spinner=False, max_entries=6)
def _tornado(cfg: tuple, seed: int, arrivals: tuple, n: int):
    return sens_mod.run_tornado(dict(cfg), kpi_col="avg_cycle_time", n_runs=int(n),
                                seed=int(seed), order_arrival_list=list(arrivals))


@st.cache_data(show_spinner=False, max_entries=6)
def _stress(cfg: tuple, seed: int, arrivals: tuple, n: int):
    scenarios = stress_mod.build_stress_scenarios(dict(cfg))
    return stress_mod.run_stress_comparison(scenarios, n_runs=int(n), seed=int(seed),
                                            order_arrival_list=list(arrivals))


def build_settings() -> dict:
    ss = st.session_state
    s = {
        "picker_num": int(ss.res_picker),
        "amr_num": int(ss.res_amr),
        "pack_station_num": int(ss.res_pack),
        "sim_duration": float(ss.sim_minutes),
        "time_model": ss.time_model,
        "pick_base_time": float(ss.pick_t),
        "transport_base_time": float(ss.trans_t),
        "pack_base_time": float(ss.pack_t),
        "time_cv": float(ss.cv),
        "amr_cross_num": int(ss.cross),
        "arrival_mode": ss.arrival_mode,
        "arrival_rate": float(ss.arrival_rate),
        "demand_multiplier": float(ss.demand_mult),
        "max_orders": int(ss.max_orders),
    }
    empirical = ss.get("empirical_csv")
    if ss.time_model == "empirical" and empirical is not None:
        try:
            s["empirical_df"] = data_io.read_empirical_csv(empirical)
        except ValueError as exc:
            st.sidebar.warning(f"经验分布 CSV 读取失败：{exc}")
    return s


def cfg_key(settings: dict) -> tuple:
    return tuple(sorted((k, v) for k, v in settings.items() if k != "empirical_df"))


def parse_arrivals() -> list:
    try:
        values = data_io.parse_order_list(st.session_state.arrival_text)
    except ValueError as exc:
        st.sidebar.error(f"到达时刻解析失败：{exc}")
        values = []
    if st.session_state.arrival_mode == "fixed_list" and not values:
        values = [0, 2, 5, 8, 12, 15, 20, 22, 28, 33]
    return values


def load_simulation(settings: dict, arrivals: list):
    if "empirical_df" in settings:
        sim = run_one_simulation(settings, order_arrival_list=arrivals,
                                 seed=int(st.session_state.seed))
        return simulation_to_dfs(sim), compute_kpis(sim)
    return _simulate(cfg_key(settings), int(st.session_state.seed), tuple(arrivals))


# ==================== 侧边栏 ====================
def set_page(key: str):
    st.session_state.page = key


def apply_preset(name: str):
    for k, v in PRESETS[name].items():
        st.session_state[k] = v


def reroll_seed():
    st.session_state.seed = (int(st.session_state.seed) + 7) % 99991


with st.sidebar:
    theme.brand()
    for key, label in NAV:
        st.button(label, key=f"nav_{key}", on_click=set_page, args=(key,),
                  type="primary" if st.session_state.page == key else "secondary",
                  width="stretch")

    theme.side_label("场景预设")
    pc = st.columns(2)
    for i, name in enumerate(PRESETS):
        pc[i % 2].button(name, key=f"preset_{name}", on_click=apply_preset,
                         args=(name,), width="stretch")

    theme.side_label("参数矩阵")
    with st.expander("资源配置", expanded=True):
        st.slider("拣选人员", 1, 6, key="res_picker")
        st.slider("AMR 机器人", 1, 10, key="res_amr")
        st.slider("打包工作台", 1, 4, key="res_pack")
    with st.expander("作业模型"):
        st.slider("仿真时长（分钟）", 120, 1440, step=30, key="sim_minutes")
        st.selectbox("作业时间分布", ["gamma", "fixed", "empirical"],
                     format_func=lambda x: MODEL_CN[x], key="time_model")
        st.slider("拣选单件（分钟）", 1.0, 12.0, step=0.5, key="pick_t")
        st.slider("AMR 单件（分钟）", 0.5, 8.0, step=0.5, key="trans_t")
        st.slider("打包单件（分钟）", 1.0, 10.0, step=0.5, key="pack_t")
        st.slider("随机波动 CV", 0.05, 1.0, step=0.05, key="cv")
        st.slider("AMR 交叉口（拥堵）", 0, 5, key="cross")
        st.file_uploader("经验分布 CSV（可选）", type=["csv"], key="empirical_csv")
    with st.expander("订单流"):
        st.selectbox("到达模式", ["poisson", "fixed_list"],
                     format_func=lambda x: ARRIVAL_CN[x], key="arrival_mode")
        st.slider("泊松到达率（单/分钟）", 0.1, 3.0, step=0.1, key="arrival_rate")
        st.text_area("固定到达时刻", key="arrival_text", height=72,
                     help="英文逗号分隔，例如 0,2,5,8,12")
        st.slider("需求倍数（压力）", 1.0, 2.5, step=0.1, key="demand_mult")
        st.slider("SLA 目标 · P95 周期（分钟）", 10, 120, step=5, key="sla")

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    st.button("↻　重新采样 · 换随机种子", on_click=reroll_seed, width="stretch")
    st.caption(f"随机种子 {st.session_state.seed}　·　参数改动即时生效")

# ==================== 计算当前仿真 ====================
settings = build_settings()
arrivals = parse_arrivals()
with st.spinner("仿真推演中…"):
    (df_order, df_event, df_queue), kpi = load_simulation(settings, arrivals)

if kpi["completed_orders"] == 0:
    st.error("当前参数下没有订单完成，请检查到达模式与仿真时长。")
    st.stop()

# ==================== 通用组件 ====================
def kpi_row(kpi: dict, settings: dict, compact: bool = False):
    c1, c2, c3, c4 = st.columns(4, gap="small")
    n = kpi["completed_orders"]
    avg, p95, tp = kpi["avg_cycle_time"], kpi["p95_cycle_time"], kpi["throughput_per_hour"]
    sla = float(st.session_state.sla)
    peak = min(
        settings["picker_num"] * 60 / settings["pick_base_time"],
        settings["amr_num"] * 60 / settings["transport_base_time"],
        settings["pack_station_num"] * 60 / settings["pack_base_time"],
    )
    theme.kpi(c1, "完成订单", f"{n:,}", "单",
              foot=f"仿真 <b>{int(settings['sim_duration'])}</b> 分钟 · 上限 {st.session_state.max_orders:,}",
              progress=n / max(1, st.session_state.max_orders), accent="#22D3EE")
    theme.kpi(c2, "平均周转周期", f"{avg:.1f}", "分钟",
              foot=f"P50 <b>{kpi['p50_cycle_time']:.1f}</b> · 最大 <b>{kpi['max_cycle_time']:.1f}</b>",
              progress=min(1.0, avg / max(1e-6, sla)), accent="#8B5CF6")
    tol = "达标" if p95 <= sla else "超标"
    color = "#4ADE80" if p95 <= sla else "#FB7185"
    theme.kpi(c3, "P95 周转周期", f"{p95:.1f}", "分钟",
              foot=f"SLA ≤ {sla:.0f} 分钟 · <b style='color:{color}'>{tol}</b>",
              progress=min(1.0, p95 / max(1e-6, sla)), accent=color)
    theme.kpi(c4, "吞吐量", f"{tp:.1f}", "件/时",
              foot=f"理论峰值 <b>{peak:.1f}</b> 件/时",
              progress=min(1.0, tp / max(1e-6, peak)), accent="#A3E635")


def insight_items(kpi: dict) -> list:
    stages = ["picker", "amr", "pack_station"]
    utils = {s: kpi[f"utilization_{s}"] for s in stages}
    waits = {"picker": kpi["avg_pick_wait"], "amr": kpi["avg_amr_wait"],
             "pack_station": kpi["avg_pack_wait"]}
    bn = kpi["bottleneck"]
    p95, sla = kpi["p95_cycle_time"], float(st.session_state.sla)
    spread = max(utils.values()) - min(utils.values())

    items = [{
        "tag": "约束环节",
        "accent": "#FB7185" if utils[bn] > .85 else "#22D3EE",
        "title": f"{RES_CN[bn]}是当前的主要约束",
        "text": (f"利用率 <b>{utils[bn]*100:.0f}%</b>，平均排队 <b>{waits[bn]:.1f} 分钟</b>，"
                 f"峰值积压 <b>{kpi[f'max_queue_{bn}']} 单</b>。"
                 + ("已越过 85% 警戒线，增配 1 个单位收益最大。"
                    if utils[bn] > .85 else "尚在安全区间，可观察后再决策。")),
    }]

    if p95 > sla:
        items.append({
            "tag": "交付时效", "accent": "#FB7185",
            "title": "P95 周期超出 SLA 承诺",
            "text": (f"95% 的订单在 <b>{p95:.1f} 分钟</b>内完成，高于目标 <b>{sla:.0f} 分钟</b>。"
                     "建议优先压缩瓶颈环节的排队时间，而非全线加人。"),
        })
    else:
        items.append({
            "tag": "交付时效", "accent": "#4ADE80",
            "title": "交付时效处于承诺范围内",
            "text": (f"P95 为 <b>{p95:.1f} 分钟</b>，低于 SLA <b>{sla:.0f} 分钟</b>，"
                     f"仍有 <b>{sla - p95:.1f} 分钟</b>缓冲。可把余量留给高峰期。"),
        })

    if spread >= .3:
        items.append({
            "tag": "结构平衡", "accent": "#FBBF24",
            "title": "产线能力不均衡，存在木桶短板",
            "text": (f"各环节利用率相差 <b>{spread*100:.0f} 个百分点</b>。"
                     "把冗余环节的资源向高负荷环节转移，通常比整体扩容更省钱。"),
        })
    else:
        items.append({
            "tag": "结构平衡", "accent": "#8B5CF6",
            "title": "各环节负荷较为均衡",
            "text": (f"利用率极差仅 <b>{spread*100:.0f} 个百分点</b>，流程衔接顺畅。"
                     "继续扩容应按同等比例增加，避免制造新的瓶颈。"),
        })
    return items


def chart(fig, key: str):
    st.plotly_chart(fig, width="stretch", theme=None, key=key,
                    config={"displayModeBar": False})


KPI_DISPLAY = {
    "value": "资源数量", "completed_orders": "完成订单", "avg_cycle_time": "平均周期",
    "std_cycle_time": "周期标准差", "p50_cycle_time": "P50周期", "p95_cycle_time": "P95周期",
    "max_cycle_time": "最大周期", "throughput_per_hour": "吞吐量",
    "avg_pick_wait": "拣选等待", "avg_amr_wait": "AMR等待", "avg_pack_wait": "打包等待",
    "utilization_picker": "拣选利用率", "utilization_amr": "AMR利用率",
    "utilization_pack_station": "打包利用率", "avg_queue_picker": "拣选平均队列",
    "avg_queue_amr": "AMR平均队列", "avg_queue_pack_station": "打包平均队列",
    "max_queue_picker": "拣选最大队列", "max_queue_amr": "AMR最大队列",
    "max_queue_pack_station": "打包最大队列",
}


def cn_table(df):
    """把英文 KPI 列名替换为中文，便于阅读"""
    return df.rename(columns=KPI_DISPLAY).round(2)


# ==================== 页面：驾驶舱 ====================
def page_dashboard():
    kpi = st.session_state["_kpi"]
    s = st.session_state["_settings"]
    bn = kpi["bottleneck"]

    theme.hero(
        eyebrow="Real-time Simulation Cockpit",
        title="仓储履约系统 · <em>数字孪生</em>驾驶舱",
        desc=("所有指标均由 SimPy 离散事件引擎实时推演：订单到达、拣选、AMR 搬运、打包，"
              "一条完整链路的效率与风险在这里一屏读完。"),
        chips=[f"仿真时长 {int(s['sim_duration'])} 分钟", MODEL_CN[s["time_model"]],
               ARRIVAL_CN[s["arrival_mode"]],
               f"拣选 {s['picker_num']} · AMR {s['amr_num']} · 打包 {s['pack_station_num']}"],
        stats=[("完成订单", f"{kpi['completed_orders']:,} 单"),
               ("吞吐量", f"{kpi['throughput_per_hour']:.1f} 件/时"),
               ("约束环节", RES_CN[bn]),
               ("随机种子", st.session_state.seed)],
    )

    kpi_row(kpi, s)

    theme.section("01", "智能洞察", "系统自动阅读仿真结果，提炼三条最值得行动的信息")
    cols = st.columns(3, gap="small")
    for col, item in zip(cols, insight_items(kpi)):
        theme.insight(col, item["title"], item["text"], item["tag"], item["accent"])

    theme.section("02", "效率脉搏", "看周期随时间如何波动，以及三个环节的负荷水位")
    left, right = st.columns([1.65, 1], gap="medium")
    with left:
        chart(viz.fig_cycle_trend(st.session_state["_df_o"]), "dash_trend")
    with right:
        chart(viz.fig_util_bars(kpi), "dash_util")

    theme.section("03", "结构透视", "周期由等待和作业共同构成，排队往往比作业更值得优化")
    left, right = st.columns(2, gap="medium")
    with left:
        chart(viz.fig_stage_decomp(st.session_state["_df_o"]), "dash_decomp")
    with right:
        chart(viz.fig_queue(st.session_state["_df_q"]), "dash_queue")


# ==================== 页面：智能配置 ====================
def apply_recommendation(rec: dict):
    st.session_state.res_picker = int(min(6, max(1, rec["picker"])))
    st.session_state.res_amr = int(min(10, max(1, rec["amr"])))
    st.session_state.res_pack = int(min(4, max(1, rec["pack_station"])))


def page_config():
    s = st.session_state["_settings"]
    theme.hero(
        eyebrow="Capacity Planning",
        title="输入目标，<em>反推</em>人车配置",
        desc=("给出计划处理量与可用工时，系统按仿真内核同一套单件作业时间口径，"
              "算出拣选、AMR、打包三条线所需的最小资源配置与班次成本。"),
        chips=["木桶效应校验", "班次成本估算", "一键写入仿真参数"],
        stats=[("拣选单件", f"{s['pick_base_time']:.1f} 分钟"),
               ("AMR 单件", f"{s['transport_base_time']:.1f} 分钟"),
               ("打包单件", f"{s['pack_base_time']:.1f} 分钟")],
    )

    theme.section("01", "目标输入", "三个数字即可完成测算")
    c1, c2, c3, c4 = st.columns(4, gap="small")
    goods_target = c1.number_input(
        "计划处理量（件）", 100, 100000,
        value=int(st.session_state.goods_target), step=100, key="goods_target")
    work_minutes = c2.number_input(
        "可用工时（分钟）", 60, 1440,
        value=int(st.session_state.work_minutes), step=60, key="work_minutes")
    target_util = c3.slider(
        "目标利用率", 0.50, 0.95,
        value=float(st.session_state.target_util), step=0.05, key="target_util")
    safety = c4.slider(
        "安全系数", 1.0, 1.5,
        value=float(st.session_state.safety), step=0.05, key="safety")

    stage_times = {"picker": s["pick_base_time"], "amr": s["transport_base_time"],
                   "pack_station": s["pack_base_time"]}
    df_req = calculator.calculate_resources(
        float(goods_target), float(work_minutes),
        float(target_util), stage_times=stage_times,
        safety_factor=float(safety))
    rec = {row["资源名称"]: int(row["建议配置"]) for _, row in df_req.iterrows()}
    util_map = {row["资源名称"]: float(row["实际利用率"]) for _, row in df_req.iterrows()}

    theme.section("02", "测算结果", "建议配置已按安全系数取整，并给出每班次成本")
    cols = st.columns(3, gap="small")
    for col, stage, name, color in zip(
            cols, ["picker", "amr", "pack_station"],
            ["拣选人员", "AMR 机器人", "打包工作台"],
            ["#22D3EE", "#8B5CF6", "#A3E635"]):
        theme.kpi(col, name, str(rec[stage]), "个",
                  foot=f"理论需求 <b>{df_req.loc[df_req['资源名称'] == stage, '理论需求量'].iloc[0]:.2f}</b> · "
                       f"利用率 <b>{util_map[stage]*100:.0f}%</b>",
                  progress=util_map[stage], accent=color)

    df_cap, system_cap = calculator.estimate_capacity(
        rec, float(work_minutes), float(target_util), stage_times=stage_times)
    cost = calculator.estimate_cost(rec)
    enough = system_cap >= float(goods_target)

    theme.section("03", "产能校验", "系统产能由最短的那块木板决定")
    left, right = st.columns([1.2, 1], gap="medium")
    with left:
        chart(viz.fig_capacity(df_cap), "cfg_capacity")
    with right:
        theme.insight(
            right, "系统产能充足" if enough else "系统产能不足",
            (f"按建议配置，一个班次可处理 <b>{system_cap:,.0f} 件</b>，"
             f"目标 <b>{goods_target:,.0f} 件</b>，"
             + (f"富余 <b>{system_cap - goods_target:,.0f} 件</b>。"
                if enough else
                f"缺口 <b>{goods_target - system_cap:,.0f} 件</b>，需要继续加配。")
             + f"<br>班次成本约 <b>{cost:,.0f} 元</b>（拣选 200 / AMR 500 / 打包台 300）。"),
            "结论", "#4ADE80" if enough else "#FB7185")
        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
        over = [RES_CN[k] for k in ("picker", "amr", "pack_station")
                if rec[k] > {"picker": 6, "amr": 10, "pack_station": 4}[k]]
        if over:
            st.warning("测算值超出滑块上限：" + "、".join(over) + "，应用时会按上限截断。")
        st.button("⚡　应用该配置到仿真", type="primary", width="stretch",
                  on_click=apply_recommendation, args=(rec,))

    with st.expander("查看测算明细"):
        st.dataframe(df_req, width="stretch", hide_index=True)


# ==================== 页面：仿真运行 ====================
def page_simulate():
    kpi = st.session_state["_kpi"]
    s = st.session_state["_settings"]
    df_order = st.session_state["_df_o"]

    theme.hero(
        eyebrow="Discrete Event Simulation",
        title="实时仿真 · <em>仓库</em>数字孪生",
        desc=("每次参数调整都会立即重算一遍完整班次。下方平面图把每笔订单落到货架位上，"
              "颜色越暖代表该单周转越慢。"),
        chips=["参数实时联动", f"随机种子 {st.session_state.seed}",
               f"{len(df_order):,} 笔订单可视化"],
        stats=[("完成订单", f"{kpi['completed_orders']:,}"),
               ("平均周期", f"{kpi['avg_cycle_time']:.1f} 分钟"),
               ("瓶颈", RES_CN[kpi["bottleneck"]])],
    )
    kpi_row(kpi, s)

    theme.section("01", "仓库态势", "点击右上角切换 2D / 3D，悬浮点位查看订单明细")
    view = st.radio("视图", ["2D 俯视平面", "3D 立体视图"], horizontal=True,
                    key="wh_view", label_visibility="collapsed")
    if view == "2D 俯视平面":
        fig = warehouse_viz.create_warehouse_2d(
            df_order, st.session_state["_df_q"], amr_num=s["amr_num"],
            picker_num=s["picker_num"], pack_num=s["pack_station_num"])
    else:
        fig = warehouse_viz.create_warehouse_3d(
            df_order, st.session_state["_df_q"], amr_num=s["amr_num"],
            picker_num=s["picker_num"], pack_num=s["pack_station_num"])
    st.plotly_chart(fig, width="stretch", theme=None,
                    config={"displayModeBar": False})

    theme.section("02", "过程细节", "分布看稳定性，节律看有没有断档")
    left, right = st.columns(2, gap="medium")
    with left:
        chart(viz.fig_cycle_hist(df_order), "sim_hist")
    with right:
        chart(viz.fig_throughput(df_order), "sim_tp")

    theme.section("03", "原始数据", "可展开核对，或前往报告中心导出")
    with st.expander(f"订单明细（{len(df_order)} 行）"):
        display = df_order.rename(columns={
            "order_id": "订单号", "arrive_time": "到达时刻", "pick_wait": "拣选等待",
            "pick_time": "拣选作业", "amr_wait": "AMR等待", "amr_time": "AMR作业",
            "pack_wait": "打包等待", "pack_time": "打包作业", "cycle_time": "周转周期"})
        st.dataframe(display, width="stretch", hide_index=True)
    with st.expander(f"事件日志（{len(st.session_state['_df_e'])} 条）"):
        st.dataframe(st.session_state["_df_e"], width="stretch", hide_index=True)
    with st.expander(f"队列采样（{len(st.session_state['_df_q'])} 条）"):
        st.dataframe(st.session_state["_df_q"], width="stretch", hide_index=True)


# ==================== 页面：瓶颈诊断 ====================
def page_diagnose():
    kpi = st.session_state["_kpi"]
    s = st.session_state["_settings"]
    df_order = st.session_state["_df_o"]

    theme.hero(
        eyebrow="Bottleneck Diagnostics",
        title="找到<em>真正</em>卡住系统的环节",
        desc=("瓶颈不是靠感觉，而是利用率、平均等待、峰值队列三项加权打分的结果。"
              "下面同时给出批量仿真的置信区间，避免被单次随机波动误导。"),
        chips=["三维加权打分", "95% 置信区间", "多方案横向对比"],
        stats=[("约束环节", RES_CN[kpi["bottleneck"]]),
               ("最高利用率", f"{max(kpi['utilization_picker'], kpi['utilization_amr'], kpi['utilization_pack_station'])*100:.0f}%"),
               ("样本订单", f"{kpi['completed_orders']:,}")],
    )

    scores = bn_mod.bottleneck_scores(kpi)
    theme.section("01", "瓶颈打分", "利用率 50% + 平均等待 30% + 峰值队列 20%")
    cols = st.columns(3, gap="small")
    for (_, row), col in zip(scores.iterrows(), cols):
        is_bn = "瓶颈" in str(row["是否瓶颈"])
        theme.kpi(col, f"{row['环节']} · 瓶颈得分", f"{row['瓶颈得分']:.2f}", "",
                  foot=f"利用率 <b>{row['利用率']*100:.0f}%</b> · 等待 <b>{row['平均等待(分钟)']:.1f}</b> 分钟"
                       f" · 队列 <b>{int(row['最大队列'])}</b>",
                  progress=float(row["瓶颈得分"]),
                  accent="#FB7185" if is_bn else "#22D3EE")

    left, right = st.columns(2, gap="medium")
    with left:
        chart(viz.fig_bottleneck_radar(kpi), "diag_radar")
    with right:
        chart(viz.fig_bottleneck_scores(scores), "diag_scores")

    theme.section("02", "处置建议", "按风险等级排序，每条都标注了失效边界")
    adv = advisor.generate_advice(
        kpi,
        resources={"picker_num": s["picker_num"], "amr_num": s["amr_num"],
                   "pack_station_num": s["pack_station_num"]},
        sla_target=float(st.session_state.sla))
    for item in adv[:4]:
        theme.advice_item(item["level"], item["title"], item["finding"],
                          item["action"], item["boundary"])

    theme.section("03", "批量仿真 · 置信区间", "重复多次并换随机种子，判断结论是否稳定")
    hit = st.toggle("启用批量仿真", key="batch_on",
                    help="N 次独立仿真后统计均值、标准差与 95% 置信区间")
    if hit:
        st.slider("重复次数 N", 3, 30, key="batch_n",
                  help="预览 5 次即可；正式结论建议 N ≥ 20")
        with st.spinner("批量推演中…"):
            runs, summary = _batch(cfg_key(s), int(st.session_state.seed),
                                   tuple(parse_arrivals()), int(st.session_state.batch_n))
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            chart(viz.fig_batch_ci(summary, "avg_cycle_time"), "diag_ci_cycle")
        with c2:
            chart(viz.fig_batch_ci(summary, "throughput_per_hour"), "diag_ci_tp")
        st.dataframe(summary, width="stretch", hide_index=True)

    theme.section("04", "方案博弈", "同一需求下，不同人车配比谁更划算")
    hit2 = st.toggle("启用多方案对比", key="cmp_on")
    if hit2:
        names = st.multiselect("参与对比的方案", list(scenario_mod.SCENARIOS.keys()),
                               default=["基础配置", "增加拣选", "增加AMR"],
                               key="cmp_names")
        st.slider("每方案重复次数", 3, 20, key="cmp_n")
        if names:
            with st.spinner("方案对比推演中…"):
                compare = _compare(cfg_key(s), int(st.session_state.seed),
                                   tuple(parse_arrivals()), tuple(names),
                                   int(st.session_state.cmp_n))
            st.markdown(scenario_mod.recommend_scenario(compare))
            c1, c2 = st.columns(2, gap="medium")
            with c1:
                chart(viz.fig_scenario_bars(compare, ("avg_cycle_time", "p95_cycle_time")),
                      "diag_cmp_bar")
            with c2:
                chart(viz.fig_scenario_radar(compare), "diag_cmp_radar")
            st.dataframe(cn_table(compare), width="stretch")
        else:
            theme.empty("至少选择一个方案")


# ==================== 页面：压力测试 ====================
def page_stress():
    s = st.session_state["_settings"]
    kpi = st.session_state["_kpi"]

    theme.hero(
        eyebrow="Stress & Sensitivity",
        title="把系统<em>推到极限</em>，看它先在哪里断",
        desc=("需求暴涨、设备停机、单参数增减——压力测试回答的是："
              "再忙一点、再坏一次，这套配置还能不能扛住。"),
        chips=["边际收益拐点", "龙卷风敏感度", "需求暴涨 / 设备故障"],
        stats=[("当前配置", f"{s['picker_num']}人 · {s['amr_num']}车 · {s['pack_station_num']}台"),
               ("平均周期", f"{kpi['avg_cycle_time']:.1f} 分钟"),
               ("吞吐", f"{kpi['throughput_per_hour']:.1f} 件/时")],
    )

    theme.section("01", "单参数扫描", "一次只加一种资源，找到继续加也没用的拐点")
    c1, c2, c3 = st.columns(3, gap="small")
    res_key = c1.selectbox("扫描资源", ["picker", "amr", "pack_station"],
                           format_func=lambda x: RES_CN[x], key="sens_res")
    metric_options = ["avg_cycle_time", "throughput_per_hour", f"utilization_{res_key}"]
    metric = c2.selectbox(
        "观察指标", metric_options,
        format_func=lambda m: {"avg_cycle_time": "平均周转周期",
                               "throughput_per_hour": "吞吐量"}.get(m, "该资源利用率"),
        key="sens_metric")
    c3.slider("每个取值重复", 2, 8, key="sens_runs")
    hit = st.toggle("运行参数扫描", key="sens_on")
    if hit:
        lo, hi = sens_mod.RESOURCE_RANGES[res_key]
        with st.spinner("扫描推演中…"):
            sens_df = _sensitivity(cfg_key(s), int(st.session_state.seed),
                                   tuple(parse_arrivals()), res_key,
                                   tuple(range(lo, hi + 1)),
                                   int(st.session_state.sens_runs))
        inflection = sens_mod.find_inflection_point(sens_df, "avg_cycle_time")
        metric_label = ("该资源利用率" if metric.startswith("utilization_")
                        else {"avg_cycle_time": "平均周转周期",
                              "throughput_per_hour": "吞吐量"}.get(metric, metric))
        left, right = st.columns([1.5, 1], gap="medium")
        with left:
            chart(viz.fig_sensitivity(sens_df, metric, RES_CN[res_key], inflection,
                                      metric_label=metric_label), "stress_sens")
        with right:
            theme.insight(
                st.container(), f"建议配置 {inflection} 个 {RES_CN[res_key]}",
                (f"当{RES_CN[res_key]}达到 <b>{inflection} 个</b>后，继续增加对平均周期的改善"
                 f"已不足 <b>5%</b>，属于边际收益递减区间。"
                 "把预算投向其它环节通常更划算。"),
                "拐点", "#FBBF24")
        st.dataframe(cn_table(sens_df), width="stretch", hide_index=True)

    theme.section("02", "龙卷风分析", "每个资源各 ±1，谁对周期影响最大一目了然")
    hit2 = st.toggle("运行龙卷风分析", key="tornado_on")
    if hit2:
        with st.spinner("敏感度推演中…"):
            tor = _tornado(cfg_key(s), int(st.session_state.seed),
                           tuple(parse_arrivals()), 2)
        chart(viz.fig_tornado(tor), "stress_tornado")
        st.dataframe(tor, width="stretch", hide_index=True)

    theme.section("03", "压力情景", "需求暴涨与设备停机叠加，检验系统的真实韧性")
    st.slider("每个情景重复次数", 2, 10, key="stress_runs")
    hit3 = st.toggle("运行压力情景", key="stress_on")
    if hit3:
        with st.spinner("压力情景推演中…"):
            compare = _stress(cfg_key(s), int(st.session_state.seed),
                              tuple(parse_arrivals()), int(st.session_state.stress_runs))
        st.markdown(stress_mod.stress_verdict(compare))
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            chart(viz.fig_scenario_bars(compare, ("avg_cycle_time", "p95_cycle_time")),
                  "stress_bar_cycle")
        with c2:
            chart(viz.fig_scenario_bars(compare, ("throughput_per_hour", "max_queue_picker")),
                  "stress_bar_tp")
        st.dataframe(cn_table(compare), width="stretch")


# ==================== 页面：报告中心 ====================
def page_report():
    kpi = st.session_state["_kpi"]
    df_order = st.session_state["_df_o"]
    df_event = st.session_state["_df_e"]
    df_queue = st.session_state["_df_q"]

    theme.hero(
        eyebrow="Report & Export",
        title="一键生成<em>可提交</em>的实验报告",
        desc=("报告包含 KPI 总览、过程图表、决策建议与数据附录，"
              "其中图表是交互式的。浏览器打开后可直接打印或另存为 PDF。"),
        chips=["自包含 HTML", "打印友好", "CSV / Excel 全量导出"],
        stats=[("订单数据", f"{len(df_order):,} 行"),
               ("事件日志", f"{len(df_event):,} 条"),
               ("队列采样", f"{len(df_queue):,} 条")],
    )

    theme.section("01", "报告信息", "填写标题与署名，报告会自动带上本次仿真参数")
    c1, c2 = st.columns(2, gap="medium")
    title = c1.text_input("报告标题", "物流系统仿真实验报告")
    author = c2.text_input("作者 / 小组", "")

    if st.button("生成 HTML 报告", type="primary", width="stretch"):
        figs = {
            "周转周期分布": viz.fig_cycle_hist(df_order, "light"),
            "周期走势": viz.fig_cycle_trend(df_order, "light"),
            "环节构成": viz.fig_stage_decomp(df_order, "light"),
            "资源利用率": viz.fig_util_bars(kpi, "light"),
            "排队变化": viz.fig_queue(df_queue, "light"),
            "履约节律": viz.fig_throughput(df_order, "light"),
        }
        adv = advisor.generate_advice(
            kpi, resources={"picker_num": st.session_state.res_picker,
                            "amr_num": st.session_state.res_amr,
                            "pack_station_num": st.session_state.res_pack},
            sla_target=float(st.session_state.sla))
        meta = {
            "资源配置": (f"拣选 {st.session_state.res_picker} 人 / AMR {st.session_state.res_amr} 台 / "
                     f"打包 {st.session_state.res_pack} 台"),
            "仿真时长": f"{st.session_state.sim_minutes} 分钟",
            "作业分布": MODEL_CN[st.session_state.time_model],
            "到达模式": ARRIVAL_CN[st.session_state.arrival_mode],
            "随机种子": st.session_state.seed,
            "作者": author or "未填写",
        }
        st.session_state.report_html = report_mod.generate_html_report(
            title, kpi, df_order, df_event, df_queue, figs,
            advisor.advice_to_dataframe(adv), meta=meta)

    if st.session_state.report_html:
        st.success("报告已生成，可直接下载打印。")
        st.download_button("⬇　下载 HTML 报告", data=st.session_state.report_html,
                           file_name=f"{title or '仿真报告'}.html", mime="text/html",
                           type="primary", width="stretch")

    theme.section("02", "数据导出", "基于当前参数下的最新仿真结果")
    adv_df = advisor.advice_to_dataframe(advisor.generate_advice(
        kpi, resources={"picker_num": st.session_state.res_picker,
                        "amr_num": st.session_state.res_amr,
                        "pack_station_num": st.session_state.res_pack},
        sla_target=float(st.session_state.sla)))
    excel_bytes = data_io.build_excel_bytes(df_order, df_event, df_queue, kpi, adv_df)
    cols = st.columns(4, gap="small")
    cols[0].download_button("订单结果 CSV", data=data_io.df_to_csv_bytes(df_order),
                            file_name="order_result.csv", mime="text/csv", width="stretch")
    cols[1].download_button("事件日志 CSV", data=data_io.df_to_csv_bytes(df_event),
                            file_name="event_log.csv", mime="text/csv", width="stretch")
    cols[2].download_button("决策建议 CSV", data=data_io.df_to_csv_bytes(adv_df),
                            file_name="decision_advice.csv", mime="text/csv", width="stretch")
    cols[3].download_button("全量 Excel", data=excel_bytes,
                            file_name="simulation_full_result.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            width="stretch")

    theme.section("03", "数据预览")
    tabs = st.tabs(["订单结果", "事件日志", "队列采样", "决策建议"])
    with tabs[0]:
        st.dataframe(df_order, width="stretch", hide_index=True)
    with tabs[1]:
        st.dataframe(df_event, width="stretch", hide_index=True)
    with tabs[2]:
        st.dataframe(df_queue, width="stretch", hide_index=True)
    with tabs[3]:
        st.dataframe(adv_df, width="stretch", hide_index=True)


# ==================== 路由 ====================
st.session_state["_kpi"] = kpi
st.session_state["_settings"] = settings
st.session_state["_df_o"] = df_order
st.session_state["_df_e"] = df_event
st.session_state["_df_q"] = df_queue

PAGES = {
    "dashboard": page_dashboard,
    "config": page_config,
    "simulate": page_simulate,
    "diagnose": page_diagnose,
    "stress": page_stress,
    "report": page_report,
}
PAGES.get(st.session_state.page, page_dashboard)()
theme.footer()
