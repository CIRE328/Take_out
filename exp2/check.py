import os
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import font_manager
from adjustText import adjust_text

# 以文件所在位置为基准，向上找项目根目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def use_chinese_font():
    """自动挑一个系统里装了的中文字体"""
    preferred = ["SimHei", "Microsoft YaHei", "PingFang SC", "Heiti SC",
                 "Songti SC", "Noto Sans CJK SC", "Source Han Sans SC",
                 "WenQuanYi Zen Hei", "Arial Unicode MS"]
    installed = {f.name for f in font_manager.fontManager.ttflist}
    for name in preferred:
        if name in installed:
            plt.rcParams["font.sans-serif"] = [name]
            plt.rcParams["axes.unicode_minus"] = False
            return name
    return None

def save(fig, name):
    """建目录 -> tight_layout -> savefig -> close"""
    out_dir = os.path.join(BASE_DIR, "output", "exp2")
    os.makedirs(out_dir, exist_ok=True)
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, name), dpi=300)
    plt.close(fig)

def draw_check1(df):
    """查案一：各骑手的超时率对比（找异常骑手）"""
    # 计算各骑手超时率并按降序排列
    rider_rate = df.groupby("rider_id")["is_overtime"].mean() * 100
    rider_rate = rider_rate.sort_values(ascending=False)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    bars = ax.bar(rider_rate.index, rider_rate.values, color="#4A87B8", width=0.6, zorder=3)

    # 把第一名（异常骑手）标成红色
    bars[0].set_color("#D9762B")

    # 在柱顶标数值
    for i, v in enumerate(rider_rate.values):
        ax.text(i, v + 1, "%.1f" % v, ha="center", va="bottom", fontsize=9)

    ax.set_title("各骑手超时率对比")
    ax.set_xlabel("骑手编号")
    ax.set_ylabel("超时率（%）")
    ax.grid(axis="y", color="#E4EAF0", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # X轴刻度旋转一下防止重叠
    plt.xticks(rotation=45)

    save(fig, "check1.png")


def draw_check2(df):
    """查案二：按天统计的超时率与天气对比"""
    df["date"] = df["order_time"].dt.date
    daily = df.groupby("date").agg(
        rate=("is_overtime", "mean"),
        weather=("weather", lambda x: x.mode()[0] if not x.mode().empty else "未知")
    )
    daily["rate"] *= 100
    anomaly_days = daily[daily["rate"] > 60].sort_index()

    fig, ax = plt.subplots(figsize=(14, 9))
    ax.plot(daily.index, daily["rate"], marker="o", markersize=3,
            color="#4A87B8", linewidth=1.5, label="每天超时率", zorder=2)

    texts = []
    for date, row in anomaly_days.iterrows():
        ax.scatter(date, row["rate"], color="red", s=60, zorder=5)

        # 直接用 text 画文本框，起点就放在数据点上方一丁点
        t = ax.text(
            date, row["rate"] + 1,  # +1 是为了防止文本框直接盖住红点
            f"{date}\n{row['weather']} | {row['rate']:.1f}%",
            color="#D9762B", fontsize=10, ha="center", va="bottom", zorder=6,
            bbox=dict(boxstyle="round,pad=0.4", fc="white", ec="#D9762B", alpha=1.0)
        )
        texts.append(t)

    # 召唤 adjustText 自动排雷（注意：这里绝对不传 arrowprops）
    adjust_text(
        texts,
        ax=ax,
    )

    ax.scatter([], [], color="red", s=60, label="超时率 > 60% 的日期")
    ax.set_title("按天统计的超时率与异常日期天气情况", fontsize=14)
    ax.set_xlabel("日期", fontsize=12)
    ax.set_ylabel("超时率（%）", fontsize=12)

    ax.legend(loc="best")
    ax.grid(axis="y", color="#E4EAF0", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.xticks(rotation=45)
    # 顶部留足空间
    plt.subplots_adjust(top=0.8, bottom=0.15)

    save(fig, "check2.png")

def main():
    use_chinese_font()

    csv_path = os.path.join(BASE_DIR, "data", "orders.csv")
    df = pd.read_csv(csv_path, encoding="utf-8-sig")
    df["order_time"] = pd.to_datetime(df["order_time"])

    draw_check1(df)
    draw_check2(df)

if __name__ == "__main__":
    main()