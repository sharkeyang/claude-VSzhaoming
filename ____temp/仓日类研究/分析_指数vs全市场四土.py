# -*- coding: utf-8 -*-
"""研究：上证指数仓日类 vs 全市场股票仓日类分布（重算四土版）。
仅靠指数走势能否决定总仓位大小？
四土重算规则（VBA IQQQ跨码_D据擎2神谕.bas L2424-2434）：
  禁土：ZE<0 且 护级∈{下,忑}
  念土：护级∈{中,下,忑}（且非禁）
  沃土：ZE>0 且 护级∈{上,忐}
  肋土：其余（忠级，或 ZE<0 的上/忐）
数据：昭明算展/谕组导出/谕组日/*.csv，col8=DXCD护级，col18=日ZE，col46=仓日类
"""
import csv, glob, os, sys
from collections import defaultdict, Counter

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DAY_DIR = os.path.join(BASE, "昭明算展", "谕组导出", "谕组日")
IDX_FILE = os.path.join(DAY_DIR, "谕组日_sh000001.csv")
OUT_DIR = os.path.join(BASE, "____temp", "仓日类研究")
os.makedirs(OUT_DIR, exist_ok=True)

COL_DATE, COL_HU, COL_ZE, COL_C46 = 0, 8, 18, 46

def norm_date(s):
    p = s.split("/")
    if len(p) != 3:
        return None
    return "%04d-%02d-%02d" % (int(p[0]), int(p[1]), int(p[2]))

def calc_tu(ze_str, hu):
    """按VBA规则重算四土。ze_str=col18字符串, hu=护级单字"""
    try:
        ze = float(ze_str)
    except Exception:
        ze = 0.0
    if ze < 0 and hu in ("下", "忑"):
        return "禁"
    if hu in ("中", "下", "忑"):
        return "念"
    if ze > 0 and hu in ("上", "忐"):
        return "沃"
    return "肋"

def main():
    files = sorted(glob.glob(os.path.join(DAY_DIR, "谕组日_*.csv")))
    files = [f for f in files if not f.endswith("sh000001.csv")]
    sys.stderr.write("股票文件数: %d\n" % len(files))

    dist_tu = defaultdict(Counter)   # date -> Counter(四土)
    dist_hu = defaultdict(Counter)   # date -> Counter(护级)
    total = Counter()

    for i, fp in enumerate(files):
        if i % 500 == 0:
            sys.stderr.write("  处理 %d/%d\n" % (i, len(files)))
        try:
            with open(fp, encoding="gbk", errors="replace") as f:
                r = csv.reader(f)
                next(r)
                for row in r:
                    if len(row) <= COL_C46:
                        continue
                    d = norm_date(row[COL_DATE])
                    if not d:
                        continue
                    hu = row[COL_HU].strip()[:1]
                    if not hu:
                        continue
                    tu = calc_tu(row[COL_ZE], hu)
                    dist_tu[d][tu] += 1
                    dist_hu[d][hu] += 1
                    total[d] += 1
        except Exception as e:
            sys.stderr.write("  ERR %s: %s\n" % (fp, e))

    # 上证指数：重算四土 + 原始仓日类
    idx = {}   # date -> (仓日类原值, 四土, 护级)
    with open(IDX_FILE, encoding="gbk", errors="replace") as f:
        r = csv.reader(f)
        next(r)
        for row in r:
            if len(row) <= COL_C46:
                continue
            d = norm_date(row[COL_DATE])
            if not d:
                continue
            hu = row[COL_HU].strip()[:1]
            tu = calc_tu(row[COL_ZE], hu)
            idx[d] = (row[COL_C46].strip(), tu, hu)

    all_dates = sorted(set(total.keys()) & set(idx.keys()))
    sys.stderr.write("共同日期 %d 天\n" % len(all_dates))

    # 明细CSV
    with open(os.path.join(OUT_DIR, "全市场四土分布.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "指数仓日类", "指数四土", "指数护级", "股票总数",
                    "沃%", "禁%", "念%", "肋%",
                    "护级上%", "忐%", "忠%", "中%", "下%", "忑%"])
        for d in all_dates:
            n = total[d]
            tu = dist_tu[d]; hu = dist_hu[d]
            pc = lambda c: round(100.0 * c / n, 1) if n else 0
            iv, itu, ihu = idx[d]
            w.writerow([d, iv, itu, ihu, n,
                        pc(tu["沃"]), pc(tu["禁"]), pc(tu["念"]), pc(tu["肋"]),
                        pc(hu["上"]), pc(hu["忐"]), pc(hu["忠"]),
                        pc(hu["中"]), pc(hu["下"]), pc(hu["忑"])])

    # 按指数四土×护级分组汇总
    summary = defaultdict(lambda: {"days": 0, "stockdays": 0, "tu": Counter(), "hu": Counter()})
    for d in all_dates:
        iv, itu, ihu = idx[d]
        key = itu + ihu   # 指数四土+护级，如 沃上 / 禁忑 / 肋忠
        s = summary[key]
        s["days"] += 1
        s["stockdays"] += total[d]
        s["tu"] += dist_tu[d]
        s["hu"] += dist_hu[d]

    lines = []
    lines.append("=== 按指数【四土+护级】分组：全市场股票平均分布 ===")
    lines.append("指数状态 | 天数 | 累计股票日 | 沃% | 禁% | 念% | 肋% | 上% | 忐% | 忠% | 中% | 下% | 忑%")
    def pct(c, tot):
        return round(100.0 * c / tot, 1) if tot else 0.0
    for key, s in sorted(summary.items(), key=lambda kv: -kv[1]["days"]):
        sd = s["stockdays"]; tu = s["tu"]; hu = s["hu"]
        lines.append("%s | %d | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s" % (
            key, s["days"], sd,
            pct(tu["沃"], sd), pct(tu["禁"], sd), pct(tu["念"], sd), pct(tu["肋"], sd),
            pct(hu["上"], sd), pct(hu["忐"], sd), pct(hu["忠"], sd),
            pct(hu["中"], sd), pct(hu["下"], sd), pct(hu["忑"], sd)))

    # 再按指数四土单独汇总（更粗粒度，回答"能否决定总仓位"）
    summary2 = defaultdict(lambda: {"days": 0, "stockdays": 0, "tu": Counter()})
    for d in all_dates:
        itu = idx[d][1]
        s = summary2[itu]
        s["days"] += 1
        s["stockdays"] += total[d]
        s["tu"] += dist_tu[d]
    lines.append("")
    lines.append("=== 按指数【四土】单独分组：全市场股票四土平均分布 ===")
    lines.append("指数四土 | 天数 | 累计股票日 | 沃% | 禁% | 念% | 肋%")
    for key in ["沃", "肋", "念", "禁"]:
        if key not in summary2:
            continue
        s = summary2[key]; sd = s["stockdays"]; tu = s["tu"]
        lines.append("%s | %d | %d | %s | %s | %s | %s" % (
            key, s["days"], sd,
            pct(tu["沃"], sd), pct(tu["禁"], sd), pct(tu["念"], sd), pct(tu["肋"], sd)))

    with open(os.path.join(OUT_DIR, "指数四土_全市场分布汇总.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    sys.stderr.write("已写 指数四土_全市场分布汇总.txt\n")

if __name__ == "__main__":
    main()
