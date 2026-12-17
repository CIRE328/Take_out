import os
import random
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score

random.seed(42)
np.random.seed(42)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ================== 做特征 ==================
def make_features(df):
    """ 特征工程：删掉没用的列，提取小时，把文字转为哑变量。传进来的 df 不包含标签列 is_overtime """
    X = df.drop(columns=["order_id", "order_time"])
    X["hour"] = pd.to_datetime(df["order_time"]).dt.hour
    X = pd.get_dummies(X, columns=["weather", "shop_type", "rider_id"])
    return X

# ================== 试模型 ==================
def try_model(i, model, X_tr, X_val, y_tr, y_val):
    """训练模型，打印一次尝试的结果，返回验证集准确率"""
    model.fit(X_tr, y_tr)
    acc_tr = accuracy_score(y_tr, model.predict(X_tr))
    acc_val = accuracy_score(y_val, model.predict(X_val))
    print(f"尝试{i} 训练集 {acc_tr:.4f} 验证集 {acc_val:.4f} {model}")
    return acc_val

# ================== 答案块 ==================
def answers(train, best, best_acc, pred):
    return { "Q1": len(train),
             "Q2": round(train["is_overtime"].mean(), 4),
             "Q3": type(best).__name__,
             "Q4": round(best_acc, 4),
             "Q5": int(pred.sum()) }

def print_answer(ans):
    print("===ANSWER===")
    for key in ["Q1", "Q2", "Q3", "Q4", "Q5"]:
        print(f"{key}={ans[key]}")
    print("===END===")

# ================== main ==================
def main():
    # 读数据
    train_path = os.path.join(BASE_DIR, "data", "train.csv")
    test_path = os.path.join(BASE_DIR, "data", "test.csv")
    train = pd.read_csv(train_path, encoding="utf-8-sig")
    test = pd.read_csv(test_path, encoding="utf-8-sig")

    # 提取标签
    y = train["is_overtime"]

    # 做特征
    X = make_features(train.drop(columns=["is_overtime"]))
    X_test = make_features(test)
    X_test = X_test.reindex(columns=X.columns, fill_value=0)

    print(f"特征：训练集 {X.shape}，测试集 {X_test.shape}")

    # 切验证集
    X_tr, X_val, y_tr, y_val = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    print(f"切分：训练 {len(X_tr)} 行，验证 {len(X_val)} 行")

    # 试模型
    models = [
        LogisticRegression(max_iter=3000),
        DecisionTreeClassifier(random_state=42),
        DecisionTreeClassifier(max_depth=3, random_state=42),
        DecisionTreeClassifier(max_depth=5, random_state=42),
        RandomForestClassifier(random_state=42)
    ]

    scores = []
    for i, model in enumerate(models, 1):
        acc = try_model(i, model, X_tr, X_val, y_tr, y_val)
        scores.append(acc)

    # 选最好的
    best_acc = max(scores)
    best_idx = scores.index(best_acc)
    best = models[best_idx]

    # 用全部7000单重训一遍
    best.fit(X, y)
    pred = best.predict(X_test)

    print(f"最终模型 {type(best).__name__} 预测 {len(pred)} 单，判为超时 {pred.sum()} 单")

    out_dir = os.path.join(BASE_DIR, "output", "exp4")
    os.makedirs(out_dir, exist_ok=True)

    pred_df = pd.DataFrame({
        "order_id": test["order_id"],
        "is_overtime": pred
    })
    pred_df.to_csv(os.path.join(out_dir, "predictions.csv"), index=False, encoding="utf-8-sig")

    print_answer(answers(train, best, best_acc, pred))

if __name__ == "__main__":
    main()
