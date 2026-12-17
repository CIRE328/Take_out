import os
import random
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

random.seed(42)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def use_chinese_font():
    preferred = ["SimHei", "Microsoft YaHei", "PingFang SC", "Heiti SC",
                 "Songti SC", "Noto Sans CJK SC", "Source Han Sans SC",
                 "WenQuanYi Zen Hei", "Arial Unicode MS"]
    installed = {f.name for f in font_manager.fontManager.ttflist}
    for name in preferred:
        if name in installed:
            plt.rcParams["font.sans-serif"] = [name]
            plt.rcParams["axes.unicode_minus"] = False
            return name
    for name in sorted(installed):
        if any(k in name for k in ("CJK", "Han", "Hei", "Song", "YaHei")):
            plt.rcParams["font.sans-serif"] = [name]
            plt.rcParams["axes.unicode_minus"] = False
            return name
    return None

def save(fig, name):
    out_dir = os.path.join(BASE_DIR, "output", "exp2")
    os.makedirs(out_dir, exist_ok=True)
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, name), dpi = 300)
    plt.close(fig)

def draw_fig1(df):
    """各种天气下的超时率对比"""
    rate = df.groupby("weather")["is_overtime"].mean() * 100
    rate = rate.reindex(["晴", "多云", "阴", "小雨", "大雨"])
    fig, ax = plt.subplots(figsize=(7, 4.5))
    bars = ax.bar(rate.index, rate.values, color="#4A87B8", width=0.6, zorder=3)
    bars[-1].set_color("#D9762B")

    for i, v in enumerate(rate.values):
        ax.text(i, v + 1, "%.1f" % v, ha="center", va="bottom", fontsize=9)

    ax.set_title("各种天气下的超时率对比")
    ax.set_xlabel("天气")
    ax.set_ylabel("超时率（%）")
    ax.grid(axis="y", color="#E4EAF0", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    legend_elements = [
        Patch(facecolor="#4A87B8", label="其他天气"),
        Patch(facecolor="#D9762B", label="大雨"),
    ]
    ax.legend(handles=legend_elements)
    save(fig, "fig1.png")

def draw_fig2(df):
    """按下单小时统计的超时率变化（横轴 0—23 时）"""
    rate = df.groupby(df["order_time"].dt.hour)["is_overtime"].mean() * 100
    rate = rate.reindex(range(0, 24), fill_value=0)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(rate.index, rate.values, marker="o", color="#4A87B8", linewidth=1.8, markersize=5)

    ax.set_title("按下单小时统计的超时率变化")
    ax.set_xlabel("下单小时")
    ax.set_ylabel("超时率（%）")
    ax.set_xticks(range(0, 24))
    ax.grid(axis="y", color="#E4EAF0", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    save(fig, "fig2.png")

def draw_fig3(df):
    """配送距离与实际送达时长的关系"""
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.scatter(df["distance_km"], df["actual_min"], s=4, alpha=0.25, color="#4A87B8")

    ax.set_title("配送距离与实际送达时长的关系")
    ax.set_xlabel("配送距离（公里）")
    ax.set_ylabel("实际送达时长（分钟）")
    ax.grid(axis="y", color="#E4EAF0", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    save(fig, "fig3.png")

def draw_fig4(df):
    """五类商家的订单量占比"""
    cnt = df["shop_type"].value_counts()

    fig, ax = plt.subplots(figsize=(6, 6))
    ax.pie(cnt.values, labels=cnt.index, autopct="%1.1f%%", startangle=90)

    ax.set_title("五类商家的订单量占比")
    save(fig, "fig4.png")

def draw_fig5(df):
    """不同商家类别的实际送达时长分布"""
    types = sorted(df["shop_type"].unique())
    data = [df[df["shop_type"] == t]["actual_min"].values for t in types]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.boxplot(data)
    ax.set_xticklabels(types)

    ax.set_title("不同商家类别的实际送达时长分布")
    ax.set_xlabel("商家类别")
    ax.set_ylabel("实际送达时长（分钟）")
    ax.grid(axis="y", color="#E4EAF0", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    save(fig, "fig5.png")

def answers(df):
    # Q1 订单记录总数
    q1 = len(df)

    # Q2 整体超时率
    q2 = round(df["is_overtime"].mean(), 4)

    # Q3 大雨天的超时率比晴天高多少个百分点
    by_weather = df.groupby("weather")["is_overtime"].mean() * 100
    q3 = round(by_weather["大雨"] - by_weather["晴"], 2)

    # Q4 平均实际送达时长最长的商家类别（要名字，用 idxmax）
    by_shop = df.groupby("shop_type")["actual_min"].mean()
    q4 = by_shop.idxmax()

    # Q5 超时率最高的骑手编号
    by_rider = df.groupby("rider_id")["is_overtime"].mean()
    q5 = by_rider.idxmax()

    # Q6 全期超时率最高的那一天（形如 2026-03-05）
    by_date = df.groupby(df["order_time"].dt.date)["is_overtime"].mean()
    q6 = str(by_date.idxmax())

    return {"Q1": q1, "Q2": q2, "Q3": q3, "Q4": q4, "Q5": q5, "Q6": q6}

def print_answer(answers_dict):
    print("===ANSWER===")
    for key in sorted(answers_dict, key=lambda k: int(k[1:])):
        value = answers_dict[key]
        if isinstance(value, float):
            value = round(value, 4)
        print(f"{key}={value}")
    print("===END===")

def main():
    use_chinese_font()

    csv_path = os.path.join(BASE_DIR, "data", "orders.csv")
    df = pd.read_csv(csv_path, encoding="utf-8-sig")
    df["order_time"] = pd.to_datetime(df["order_time"])

    draw_fig1(df)
    draw_fig2(df)
    draw_fig3(df)
    draw_fig4(df)
    draw_fig5(df)

    print_answer(answers(df))

if __name__ == "__main__":
    main()