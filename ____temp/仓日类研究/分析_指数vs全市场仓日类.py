# -*- coding: utf-8 -*-
"""研究：上证指数仓日类 vs 全市场股票仓日类分布。
仅靠指数走势能否决定总仓位大小？
数据：昭明算展/谕组导出/谕组日/*.csv（5325只，col46=仓日类，GBK编码）
"""
import csv, glob, os, sys
from collections import defaultdict, Counter

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DAY_DIR = os.path.join(BASE, "昭明算展", "谕组导出", "谕组日")
IDX_FILE = os.path.join(DAY_DIR, "谕组日_sh000001.csv")
OUT_DIR = os.path.join(BASE, "____temp", "仓日类研究")
os.makedirs(OUT_DIR, exist_ok=True)

COL_DATE = 0
COL_C46 = 46  # 仓日类

def norm_date(s):
    # 2026/10/30 -> 2026-10-30
    p = s.split("/")
    if len(p) != 3:
        return s
    return "%04d-%02d-%02d" % (int(p[0]), int(p[1]), int(p[2]))

TU = set("禁念沃肋")        # 四土
HU = set("上下忐忠忑中")     # 护级六态
DUAN = set("abcryz")        # 护段

def c46_parts(v):
    """拆解仓日类。实际导出格式（2026-10-30数据）：
    长度3 = 土型+护级+护段，如 禁忑y / 肋忠a / 念中z
    长度2 = 护级+护段（无土型前缀，早期/沃土省略），如 上a / 忐b / 上z
    返回 (操作, 土型, 护级, 护段)
    """
    if not v:
        return ("", "", "", "")
    if len(v) >= 3 and v[0] in TU and v[1] in HU:
        return ("", v[0], v[1], v[2])
    if len(v) == 2 and v[0] in HU and v[1] in DUAN:
        return ("", "", v[0], v[1])
    # 兜底
    return ("", v[0] if v[0] in TU else "", v[0] if v[0] in HU else (v[1] if len(v)>1 and v[1] in HU else ""), v[-1])

def main():
    files = sorted(glob.glob(os.path.join(DAY_DIR, "谕组日_*.csv")))
    files = [f for f in files if not f.endswith("sh000001.csv")]
    sys.stderr.write("股票文件数: %d\n" % len(files))

    # date -> Counter(仓日类原值)
    dist_full = defaultdict(Counter)
    # date -> Counter(土型)
    dist_tu = defaultdict(Counter)
    # date -> Counter(护级)
    dist_hu = defaultdict(Counter)
    # date -> 股票总数
    total = Counter()

    for i, fp in enumerate(files):
        if i % 500 == 0:
            sys.stderr.write("  处理 %d/%d\n" % (i, len(files)))
        try:
            with open(fp, encoding="gbk", errors="replace") as f:
                r = csv.reader(f)
                next(r)  # skip header
                for row in r:
                    if len(row) <= COL_C46:
                        continue
                    d = norm_date(row[COL_DATE])
                    v = row[COL_C46].strip()
                    if not d or not v:
                        continue
                    op, tu, hu, _ = c46_parts(v)
                    dist_full[d][v] += 1
                    dist_tu[d][tu] += 1
                    dist_hu[d][hu] += 1
                    total[d] += 1
        except Exception as e:
            sys.stderr.write("  ERR %s: %s\n" % (fp, e))

    # 上证指数 date -> 仓日类
    idx = {}
    with open(IDX_FILE, encoding="gbk", errors="replace") as f:
        r = csv.reader(f)
        next(r)
        for row in r:
            if len(row) <= COL_C46:
                continue
            d = norm_date(row[COL_DATE])
            v = row[COL_C46].strip()
            if d and v:
                idx[d] = v

    # 保存原始分布（按日期）
    all_dates = sorted(set(dist_full.keys()) & set(idx.keys()))
    with open(os.path.join(OUT_DIR, "全市场仓日类分布.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "指数仓日类", "股票总数",
                    "沃土数", "禁土数", "念土数", "肋土数", "无土型数",
                    "护级上", "护级中", "护级下", "护级忐", "护级忠", "护级忑"])
        for d in all_dates:
            n = total[d]
            tu = dist_tu[d]; hu = dist_hu[d]
            w.writerow([d, idx[d], n,
                        tu.get("沃", 0), tu.get("禁", 0), tu.get("念", 0), tu.get("肋", 0),
                        n - sum(tu.values()),
                        hu.get("上", 0), hu.get("中", 0), hu.get("下", 0),
                        hu.get("忐", 0), hu.get("忠", 0), hu.get("忑", 0)])
    sys.stderr.write("已写 全市场仓日类分布.csv，共同日期 %d 天\n" % len(all_dates))

    # 汇总：按指数仓日类分组，统计全市场平均分布
    # 指数仓日类也拆解
    grp_op = defaultdict(lambda: [0, 0])   # 指数操作 -> [多持股票占比和, 天数]
    grp_tu = defaultdict(lambda: defaultdict(lambda: [0.0, 0]))
    grp_hu = defaultdict(lambda: defaultdict(lambda: [0.0, 0]))
    # 更简单：直接按指数仓日类原值分组，累加各占比
    summary = defaultdict(lambda: {"n": 0, "tu": Counter(), "hu": Counter(), "stockdays": 0})
    for d in all_dates:
        iv = idx[d]
        n = total[d]
        s = summary[iv]
        s["n"] += 1
        s["stockdays"] += n
        for k, c in dist_tu[d].items():
            s["tu"][k] += c
        for k, c in dist_hu[d].items():
            s["hu"][k] += c

    lines = []
    lines.append("指数仓日类 | 天数 | 累计股票日 | 沃% | 禁% | 念% | 肋% | 护级上% | 忐% | 忠% | 中% | 下% | 忑%")
    def pct(c, tot):
        return round(100.0 * c / tot, 1) if tot else 0.0
    for iv, s in sorted(summary.items(), key=lambda kv: -kv[1]["n"]):
        sd = s["stockdays"]
        tu = s["tu"]; hu = s["hu"]
        lines.append("%s | %d | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s" % (
            iv, s["n"], sd,
            pct(tu["沃"], sd), pct(tu["禁"], sd), pct(tu["念"], sd), pct(tu["肋"], sd),
            pct(hu["上"], sd), pct(hu["忐"], sd), pct(hu["忠"], sd),
            pct(hu["中"], sd), pct(hu["下"], sd), pct(hu["忑"], sd)))
    with open(os.path.join(OUT_DIR, "指数仓日类_全市场分布汇总.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    sys.stderr.write("已写 指数仓日类_全市场分布汇总.txt\n")

if __name__ == "__main__":
    main()
