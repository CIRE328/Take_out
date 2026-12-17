# -*- coding: utf-8 -*-
"""
提交前自检脚本
==============
用法：把本文件放在项目根目录（与 data、exp1、exp2 同级），然后执行

    python self_check.py

它会检查目录结构、程序能否运行、答案块格式是否正确。
全部通过再提交，可以避免绝大多数「程序跑不起来」造成的丢分。

【注意】本脚本只检查格式，不检查答案对不对。
       全部通过不代表你能拿满分，只代表你的作业能被正常评阅。
"""
import os
import re
import sys
import csv
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
TIMEOUT = 90          # 自检放宽到 90 秒，正式评分为 60 秒

# 每个实验：答案块需要的键 / 必须生成的文件
SPEC = {
    "exp1": {"keys": ["Q1", "Q2", "Q3", "Q4", "Q5"],
             "src": ["main.py", "game_core.py", "gui.py"],
             "out": ["output/exp1/rider_stats.json"]},
    "exp2": {"keys": ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"],
             "src": ["main.py"],
             "out": ["output/exp2/fig%d.png" % i for i in range(1, 6)]},
    "exp3": {"keys": ["Q%d" % i for i in range(1, 9)],
             "src": ["main.py"],
             "out": ["output/exp3/orders_clean.csv"]},
    "exp4": {"keys": ["Q1", "Q2", "Q3", "Q4", "Q5"],
             "src": ["main.py"],
             "out": ["output/exp4/predictions.csv"]},
}

DATA_FILES = ["orders_sample.csv", "orders.csv", "orders_raw.csv",
              "train.csv", "test.csv"]

passed, failed, warned = [], [], []


def ok(msg):
    passed.append(msg)
    print("  [通过] " + msg)


def bad(msg, how=""):
    failed.append(msg)
    print("  [失败] " + msg + (("\n         → " + how) if how else ""))


def warn(msg, how=""):
    warned.append(msg)
    print("  [提醒] " + msg + (("\n         → " + how) if how else ""))


# ------------------------------------------------------------------
def check_layout():
    print("\n【1/5】目录结构")
    folder = os.path.basename(ROOT)
    if not folder.startswith("实验源代码-"):
        warn("当前文件夹名是「%s」" % folder,
             "提交时必须改成「实验源代码-班级-学号-姓名」")
    else:
        parts = folder.split("-")
        if len(parts) != 4 or not all(parts):
            warn("文件夹名「%s」格式不对" % folder,
                 "应为 实验源代码-班级-学号-姓名，用英文短横线连接，四段都不能空")
        else:
            ok("文件夹命名规范：" + folder)

    if not os.path.isdir(os.path.join(ROOT, "data")):
        bad("缺少 data 文件夹", "把老师提供的 data 文件夹原样放到项目根目录")
        return
    missing = [f for f in DATA_FILES
               if not os.path.isfile(os.path.join(ROOT, "data", f))]
    if missing:
        bad("data 缺少文件：" + "、".join(missing), "从雨课堂重新下载数据包")
    else:
        ok("data 文件夹完整，5 个数据文件齐全")

    for exp in SPEC:
        d = os.path.join(ROOT, exp)
        if not os.path.isdir(d):
            bad("缺少 %s 文件夹" % exp)
            continue
        lack = [f for f in SPEC[exp]["src"]
                if not os.path.isfile(os.path.join(d, f))]
        if lack:
            bad("%s 缺少：%s" % (exp, "、".join(lack)))
        else:
            ok("%s 源文件齐全（%s）" % (exp, "、".join(SPEC[exp]["src"])))


def check_source_rules():
    print("\n【2/5】代码规范静态检查")
    for exp in sorted(SPEC):
        for name in SPEC[exp]["src"]:
            path = os.path.join(ROOT, exp, name)
            if not os.path.isfile(path):
                continue
            try:
                code = open(path, encoding="utf-8").read()
            except UnicodeDecodeError:
                bad("%s/%s 不是 UTF-8 编码" % (exp, name),
                    "把文件另存为 UTF-8")
                continue

            # 去掉注释和字符串后再找 input(，避免误报
            stripped = re.sub(r"#.*", "", code)
            stripped = re.sub(r'(""".*?"""|\'\'\'.*?\'\'\')', "", stripped, flags=re.S)
            if re.search(r"\binput\s*\(", stripped):
                bad("%s/%s 使用了 input()" % (exp, name),
                    "批量评分时程序会卡住等待输入，直接判零。请删除")

            for m in re.finditer(r'["\']([A-Za-z]:[\\/][^"\']*|/(?:home|Users|mnt)/[^"\']*)["\']', code):
                bad("%s/%s 出现绝对路径：%s" % (exp, name, m.group(1)[:48]),
                    "改成以项目根目录为基准的相对路径，如 data/orders.csv")
                break
    if not failed:
        ok("未发现 input() 与绝对路径")


def parse_answer_block(text):
    """返回 (答案字典, 错误列表)"""
    errs = []
    if "===ANSWER===" not in text:
        return None, ["没有找到 ===ANSWER=== 起始行"]
    if "===END===" not in text:
        return None, ["没有找到 ===END=== 结束行"]
    block = text.split("===ANSWER===", 1)[1].split("===END===", 1)[0]
    answers = {}
    for raw in block.strip().splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        if line != line.strip():
            errs.append("这一行前面有多余空格：%r" % raw)
            line = line.strip()
        if "=" not in line:
            errs.append("这一行不是 键=值 的形式：%r" % line)
            continue
        k, v = line.split("=", 1)
        if k != k.strip() or v != v.strip():
            errs.append("等号两边不能有空格：%r" % line)
        k, v = k.strip(), v.strip()
        if not re.fullmatch(r"Q\d+", k):
            errs.append("键名必须形如 Q1、Q2，实际是 %r" % k)
        if re.fullmatch(r"-?\d+\.\d+", v) and len(v.split(".")[1]) > 4:
            errs.append("%s 的小数超过 4 位（%s），请用 round(值, 4)" % (k, v))
        answers[k] = v
    return answers, errs


def run_all():
    print("\n【3/5】运行四个程序")
    results = {}
    for exp in sorted(SPEC):
        entry = os.path.join(exp, "main.py")
        if not os.path.isfile(os.path.join(ROOT, entry)):
            continue
        print("  正在运行 python %s ..." % entry)
        try:
            r = subprocess.run([sys.executable, entry], cwd=ROOT,
                               capture_output=True, timeout=TIMEOUT,
                               stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            bad("%s 超过 %d 秒未结束" % (entry, TIMEOUT),
                "检查是不是有死循环，或者用了 input()、plt.show() 阻塞了程序")
            results[exp] = None
            continue
        out = r.stdout.decode("utf-8", "replace")
        err = r.stderr.decode("utf-8", "replace")
        if r.returncode != 0:
            tail = [ln for ln in err.strip().splitlines() if ln.strip()][-3:]
            bad("%s 运行报错" % entry, "\n         → ".join(tail) if tail else "无错误信息")
            results[exp] = None
        else:
            ok("%s 运行成功" % entry)
            results[exp] = out
    return results


def check_answers(results):
    print("\n【4/5】答案块格式")
    for exp in sorted(SPEC):
        out = results.get(exp)
        if out is None:
            continue
        answers, errs = parse_answer_block(out)
        if answers is None:
            bad("%s 答案块缺失：%s" % (exp, errs[0]),
                "程序最后必须打印 ===ANSWER=== 与 ===END===，参见指导书 1.5 节")
            continue
        for e in errs:
            bad("%s 答案块格式：%s" % (exp, e))
        need = SPEC[exp]["keys"]
        lack = [k for k in need if k not in answers]
        extra = [k for k in answers if k not in need]
        if lack:
            bad("%s 答案块缺少：%s" % (exp, "、".join(lack)))
        if extra:
            warn("%s 答案块多出：%s" % (exp, "、".join(extra)), "多余的键会被忽略")
        if not lack and not errs:
            ok("%s 答案块格式正确，%d 个答案齐全" % (exp, len(need)))


def check_outputs():
    print("\n【5/5】输出文件")
    for exp in sorted(SPEC):
        for rel in SPEC[exp]["out"]:
            path = os.path.join(ROOT, rel)
            if not os.path.isfile(path):
                bad("缺少输出文件 %s" % rel,
                    "确认程序里用 os.makedirs(路径, exist_ok=True) 建了目录")
            elif os.path.getsize(path) == 0:
                bad("%s 是空文件" % rel)
            else:
                ok("%s 已生成" % rel)

    # predictions.csv 额外检查行数与表头
    pred = os.path.join(ROOT, "output/exp4/predictions.csv")
    test = os.path.join(ROOT, "data/test.csv")
    if os.path.isfile(pred) and os.path.isfile(test):
        try:
            with open(pred, encoding="utf-8-sig") as f:
                rows = list(csv.reader(f))
            header, body = rows[0], [r for r in rows[1:] if r]
            if [c.strip() for c in header] != ["order_id", "is_overtime"]:
                bad("predictions.csv 表头是 %s" % header,
                    "必须是 order_id,is_overtime 两列，顺序不能反")
            with open(test, encoding="utf-8-sig") as f:
                n_test = sum(1 for _ in f) - 1
            if len(body) != n_test:
                bad("predictions.csv 有 %d 行，应为 %d 行" % (len(body), n_test))
            else:
                ok("predictions.csv 行数正确（%d 行）" % n_test)
            badv = {r[1].strip() for r in body} - {"0", "1"}
            if badv:
                bad("predictions.csv 里出现了非 0/1 的值：%s"
                    % "、".join(list(badv)[:3]),
                    "必须提交 0 或 1，不能提交概率")
        except Exception as e:
            bad("predictions.csv 无法解析：%s" % e)


def main():
    print("=" * 62)
    print("《Python编程与数据分析基础》 提交前自检")
    print("检查目录：" + ROOT)
    print("=" * 62)

    check_layout()
    check_source_rules()
    results = run_all()
    check_answers(results)
    check_outputs()

    print("\n" + "=" * 62)
    print("通过 %d 项，失败 %d 项，提醒 %d 项" % (len(passed), len(failed), len(warned)))
    if failed:
        print("\n还有问题需要解决：")
        for m in failed:
            print("  - " + m)
        print("\n改好之后再跑一次本脚本。")
    else:
        print("\n格式检查全部通过，可以提交了。")
        print("再次提醒：本脚本只检查格式，不检查答案对不对。")
    print("=" * 62)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
