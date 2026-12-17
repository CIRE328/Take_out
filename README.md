# Take_out — 外卖订单数据分析实验

《Python 编程与数据分析基础》课程四个实验的源代码与输出结果。四个实验围绕同一份外卖配送订单数据，依次完成**面向对象建模 + 图形界面**、**数据可视化**、**数据清洗**、**机器学习建模**。

## 目录结构

```
Take_out/
├── data/                 # 老师提供的原始数据（勿改）
│   ├── orders_sample.csv # 实验一：订单样例（9000 行）
│   ├── orders.csv        # 实验二：可视化用数据（9000 行）
│   ├── orders_raw.csv    # 实验三：含脏数据的原始表
│   ├── train.csv         # 实验四：训练集（7000 行）
│   └── test.csv          # 实验四：测试集（3000 行）
├── exp1/
│   ├── game_core.py      # Order / Rider 两个类（订单与骑手模型）
│   ├── main.py           # 批量派单模拟，统计骑手超时率
│   └── gui.py            # tkinter 图形界面版派单模拟
├── exp2/
│   ├── main.py           # 5 张统计图表（fig1~fig5）
│   └── check.py          # 2 张排查图表（check1、check2）
├── exp3/
│   └── main.py           # 体检 + 8 步清洗，输出干净数据
├── exp4/
│   └── main.py           # 5 个候选模型对比，输出超时预测
├── output/               # 程序运行产物（由代码自动创建）
│   ├── exp1/             # rider_stats.json、best_score.txt
│   ├── exp2/             # fig1~fig5.png、check1~check2.png
│   ├── exp3/             # orders_clean.csv
│   └── exp4/             # predictions.csv
├── self_check.py         # 提交前自检脚本
└── README.md
```

## 外部库（重点）

### 第三方库（需要额外安装）

| 库 | 版本要求 | 用在哪里 | 用途 |
| --- | --- | --- | --- |
| **pandas** | 2.x | exp2 / exp3 / exp4 | 读取 CSV、分组聚合、时间解析、缺失值填充、哑变量转换 |
| **numpy** | 1.26+ / 2.x | exp3 / exp4 | 数值运算、随机种子 |
| **matplotlib** | 3.7+ | exp2 | 绘制柱状图、折线图、散点图、饼图、箱线图 |
| **scikit-learn** | 1.3+ | exp4 | 数据集切分、逻辑回归、决策树、随机森林、准确率评估 |
| **adjustText** | 0.8+ | exp2/check.py | 自动调整散点图文字标签位置，避免标签互相重叠 |

### Python 标准库（无需安装）

| 模块 | 用在哪里 | 用途 |
| --- | --- | --- |
| `tkinter` / `tkinter.ttk` / `tkinter.font` / `messagebox` | exp1/gui.py | 图形界面（Windows 下随官方 Python 一起安装） |
| `ctypes` | exp1/gui.py | 调用 Win32 API 做高 DPI 适配 |
| `csv` | exp1 | 读取订单 CSV |
| `json` | exp1 | 保存骑手统计结果 |
| `os` / `random` / `time` | 各实验 | 路径拼接、固定随机种子、界面计时 |
| `re` / `sys` / `subprocess` | self_check.py | 代码规范静态检查与批量运行自检 |

> `tkinter` 是标准库，但部分 Linux 发行版需要单独安装（如 `apt install python3-tk`）。

### 安装方式

推荐使用 conda 创建独立环境后安装（不要污染 base 环境）：

```bash
conda create -n bookloop python=3.11 -y
conda activate bookloop
conda install pandas numpy matplotlib scikit-learn -y
conda install -c conda-forge adjusttext -y
```

若使用 pip：

```bash
pip install pandas numpy matplotlib scikit-learn adjustText
```

## 运行方法

所有脚本都以**项目根目录**为运行基准，路径全部用相对方式拼接，可在任意机器上直接运行。

```bash
# 实验一：类建模 + 批量派单模拟（控制台）
python exp1/main.py

# 实验一：图形界面版本
python exp1/gui.py

# 实验二：生成 5 张统计图表
python exp2/main.py

# 实验二：生成 2 张异常排查图表
python exp2/check.py

# 实验三：数据体检 + 8 步清洗
python exp3/main.py

# 实验四：模型对比与超时预测
python exp4/main.py

# 提交前一键自检（检查目录、代码规范、运行结果、输出文件）
python self_check.py
```

所有程序运行结束时都会在控制台打印统一的答案块，供自动评分读取：

```
===ANSWER===
Q1=...
Q2=...
===END===
```

## 各实验说明

### 实验一：面向对象与图形界面（exp1）

- `game_core.py` 定义 `Order`（订单：编号、商家类别、距离、金额、件数、承诺时长）与 `Rider`（骑手：最大载单量 3、在手持单、累计单量、超时单量）。
- `main.py` 用固定随机种子把样例订单轮流派给 3 名骑手，每 9 单结算一次，统计总单量、超时单量、整体超时率、最优骑手，并写出 `output/exp1/rider_stats.json`。
- `gui.py` 提供 tkinter 可视化界面：实时显示骑手状态、在途订单、超时情况与分数。

### 实验二：数据可视化（exp2）

基于 `data/orders.csv`，用 matplotlib 生成 5 张图：

1. 各种天气下的超时率对比（柱状图）
2. 按下单小时统计的超时率变化（折线图，0—23 时）
3. 配送距离与实际送达时长的关系（散点图）
4. 五类商家的订单量占比（饼图）
5. 不同商家类别的送达时长分布（箱线图）

`check.py` 额外生成两张排查图（各骑手超时率、异常日期定位），中文标签通过 `font_manager` 自动挑选系统已装字体（SimHei / Microsoft YaHei 等）。

### 实验三：数据清洗（exp3）

对 `data/orders_raw.csv` 先做数据体检（重复行、斜杠时间格式、商家类别空格、异常距离、负金额、超长时长、缺失气温/天气），再依次执行 8 步清洗：

1. 去重　2. 解析两种时间格式　3. 去除类别前后空格　4. 距离单位从米修正为公里　5. 删除退款（负金额）单　6. 删除故障（时长 > 300 分钟）单　7. 按月份中位数填补气温　8. 用众数填补天气

清洗结果写入 `output/exp3/orders_clean.csv`。

### 实验四：机器学习预测超时（exp4）

- 特征工程：去掉 `order_id`、`order_time`，从下单时间提取小时，对 `weather`、`shop_type`、`rider_id` 做独热编码，并保证测试集列与训练集对齐。
- 按 8:2 切分训练/验证集，依次尝试逻辑回归、决策树（默认/深度3/深度5）、随机森林共 5 个模型，比较验证集准确率。
- 选取最优模型在全部训练集上重训，对 `data/test.csv` 预测是否超时，写入 `output/exp4/predictions.csv`（两列：`order_id,is_overtime`，取值为 0/1）。

## 说明

- 所有随机过程都固定了 `random.seed(42)` / `np.random.seed(42)`，结果可复现。
- 所有路径均以脚本所在目录向上推两级得到项目根目录，不存在硬编码绝对路径。
- 程序不使用 `input()`，`matplotlib` 统一 `savefig` 后 `close`，不会因弹窗阻塞批量评分。
- 图表以 300 dpi 保存到 `output/exp2/`。
