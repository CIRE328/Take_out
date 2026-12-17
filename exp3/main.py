import os
import random
import numpy as np
import pandas as pd

random.seed(42)
np.random.seed(42)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ================== 任务1：体检 ==================
def check(df):
    """严格按指导书要求输出体检结果，不加多余修饰"""
    print(f"原始数据 {df.shape}")
    print(f"重复的行 {df.duplicated().sum()}")
    print(f"斜杠格式的时间 {df['order_time'].str.contains('/').sum()}")
    print(f"带空格的商家类别 {df['shop_type'].str.contains(' ').sum()}")
    print(f"距离大于50 {(df['distance_km'] > 50).sum()}")
    print(f"金额小于0 {(df['order_amount'] < 0).sum()}")
    print(f"时长大于300 {(df['actual_min'] > 300).sum()}")
    print(f"气温缺失 {df['temperature'].isna().sum()}")
    print(f"天气缺失 {df['weather'].isna().sum()}")

# ================== 任务2：8步清洗 ==================
def step1(df):
    df = df.drop_duplicates(keep="first")
    print(f"步骤1去重：剩 {len(df)} 行，重复的还剩 {df.duplicated().sum()}")
    return df

def step2(df):
    fmt1, fmt2 = "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M"
    t1 = pd.to_datetime(df["order_time"], format=fmt1, errors="coerce")
    t2 = pd.to_datetime(df["order_time"], format=fmt2, errors="coerce")
    df["order_time"] = t1.fillna(t2)
    print(f"步骤2解析时间：剩 {len(df)} 行，没解析出来的还剩 {df['order_time'].isna().sum()}")
    return df

def step3(df):
    df["shop_type"] = df["shop_type"].str.strip()
    print(f"步骤3去空格：剩 {len(df)} 行，带空格的还剩 {df['shop_type'].str.contains(' ').sum()}")
    return df

def step4(df):
    big = df["distance_km"] > 50
    df.loc[big, "distance_km"] = (df.loc[big, "distance_km"] / 1000).round(2)
    print(f"步骤4改单位：剩 {len(df)} 行，大于50的还剩 {(df['distance_km'] > 50).sum()}")
    return df

def step5(df):
    df = df[df["order_amount"] >= 0]
    print(f"步骤5删退款单：剩 {len(df)} 行，负金额还剩 {(df['order_amount'] < 0).sum()}")
    return df

def step6(df):
    df = df[df["actual_min"] <= 300]
    print(f"步骤6删故障单：剩 {len(df)} 行，超过300的还剩 {(df['actual_min'] > 300).sum()}")
    return df

def step7(df):
    month = df["order_time"].dt.month
    df["temperature"] = df.groupby(month)["temperature"].transform(lambda s: s.fillna(s.median()))
    print(f"步骤7填气温：剩 {len(df)} 行，气温缺失还剩 {df['temperature'].isna().sum()}")
    return df

def step8(df):
    df["weather"] = df["weather"].fillna(df["weather"].mode()[0])
    print(f"步骤8填天气：剩 {len(df)} 行，天气缺失还剩 {df['weather'].isna().sum()}")
    return df

# ================== 任务3：输出与答案块 ==================
def answers(df):
    return {
        "Q1": len(df),
        "Q2": round(df["distance_km"].mean(), 4),
        "Q3": round(df["order_amount"].mean(), 4),
        "Q4": round(df["actual_min"].mean(), 4),
        "Q5": round(df["is_overtime"].mean(), 4),
        "Q6": df["shop_type"].nunique(),
        "Q7": round(df["temperature"].mean(), 4),
        "Q8": int(df.isna().sum().sum())
    }

def print_answer(ans):
    print("===ANSWER===")
    for key in ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8"]:
        print(f"{key}={ans[key]}")
    print("===END===")

def main():
    csv_path = os.path.join(BASE_DIR, "data", "orders_raw.csv")
    df = pd.read_csv(csv_path, encoding="utf-8-sig")

    # 体检输出（仅这9行）
    check(df)

    # 清洗输出（仅这8行）
    df = step1(df)
    df = step2(df)
    df = step3(df)
    df = step4(df)
    df = step5(df)
    df = step6(df)
    df = step7(df)
    df = step8(df)

    # 存盘（不打印任何提示，静默保存）
    out_dir = os.path.join(BASE_DIR, "output", "exp3")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "orders_clean.csv")
    df.to_csv(out_path, index=False, encoding="utf-8-sig")

    # 打印答案块
    print_answer(answers(df))

if __name__ == "__main__":
    main()