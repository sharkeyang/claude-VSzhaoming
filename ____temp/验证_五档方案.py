# -*- coding: utf-8 -*-
"""
五档方案全量验证：金 / 银唏 / 嘘 / 尿 / 屎（新四域改为去ZB后，势型在空头侧保留嘘/尿拆分）
验证维度：
  A. 五档梯度总表（下周/4周/8周收益）
  B. 五档状态平均持续周数（操作粘性）
  C. 金拆分：护级（甲乙己满仓 vs 丙丁戊中性）× 虎（四态退出）
  D. 银唏拆分：护级 × 虎
  E. 空头三档（嘘/尿/屎）× 护级 × 虎
  F. 五档 × 周层大局首字母交叉（与现行框架的信息重叠度）
"""
import os, glob, re
from itertools import groupby
import pandas as pd

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '昭明算展', '谕组周')
NEED = ['主期', '周涨', '护型', 'ZB周', 'AB周', '周势型(WXCD护型)', '大局周']
files = sorted(glob.glob(os.path.join(SRC, '谕组周_*.csv')))
print(f'文件数: {len(files)}')

pat = re.compile(r'[金银唏嘘屎尿]')
D5 = {'金': '金', '银': '银唏', '唏': '银唏', '嘘': '嘘', '尿': '尿', '屎': '屎'}

parts, runs = [], []
bad = 0
for fp in files:
    try:
        df = pd.read_csv(fp, encoding='gbk', dtype=str, engine='c')
        df = df[NEED].copy()
        df['周涨'] = pd.to_numeric(df['周涨'], errors='coerce')
        for c in ['ZB周', 'AB周']:
            df[c] = pd.to_numeric(df[c], errors='coerce')
        st = df['周势型(WXCD护型)'].fillna('')
        df['势型'] = st.map(lambda s: pat.search(s).group(0) if pat.search(s) else '')
        df = df[(df['势型'] != '') & df['周涨'].notna()].reset_index(drop=True)
        df = df.sort_values('主期', kind='stable').reset_index(drop=True)
        df['五档'] = df['势型'].map(D5)
        s = df['周涨']
        df['下周涨'] = s.shift(-1)
        df['涨4周'] = sum(s.shift(-k) for k in range(1, 5))
        df['涨8周'] = sum(s.shift(-k) for k in range(1, 9))
        df['护级'] = df['护型'].fillna('').str[1].where(df['护型'].fillna('').str.len() >= 2, '')
        df['虎'] = (df['AB周'] < 0) & (df['ZB周'] < 0)
        dj = df['大局周'].fillna('')
        df['大局'] = dj.str[0].where(dj.str[0].isin(['H', 'P', 'Q', 'X', 'Z']), '')
        parts.append(df[['五档', '下周涨', '涨4周', '涨8周', '护级', '虎', '大局']])
        # 持续时长：同一五档连续周数
        seq = df['五档'].tolist()
        for k, g in groupby(seq):
            n = len(list(g))
            runs.append((k, n))
    except Exception:
        bad += 1
print(f'坏文件: {bad}')

data = pd.concat(parts, ignore_index=True)
data = data.dropna(subset=['下周涨'])
print(f'总样本: {len(data):,} 周\n')


def stat(g, label):
    n = len(g)
    if n == 0:
        print(f'{label:<14} N=0')
        return
    nx, n4, n8 = g['下周涨'], g['涨4周'].dropna(), g['涨8周'].dropna()
    print(f'{label:<14} N={n:>9,}  下周={nx.mean():+.3f}%  >0率={100*(nx>0).mean():5.2f}%  ≥3%={100*(nx>=3).mean():5.2f}%  '
          f'4周={n4.mean():+.3f}%  8周={n8.mean():+.3f}%  8周>0={100*(n8>0).mean():5.2f}%')


print('===== A. 五档梯度总表 =====')
for d in ['金', '银唏', '嘘', '尿', '屎']:
    stat(data[data['五档'] == d], d)

print('\n===== B. 五档状态平均持续周数（同档连续）=====')
import collections
agg = collections.defaultdict(lambda: [0, 0])
for k, n in runs:
    agg[k][0] += n
    agg[k][1] += 1
for k in ['金', '银唏', '嘘', '尿', '屎']:
    tot, cnt = agg[k]
    if cnt:
        print(f'{k:<6} 平均持续={tot/cnt:5.2f} 周  (段数={cnt:,})')

print('\n===== C. 金拆分（操作：介入持有区）=====')
j = data[data['五档'] == '金']
stat(j, '金·全部')
stat(j[j['护级'].isin(['甲', '乙', '己'])], '  甲乙己')
stat(j[j['护级'].isin(['丙', '丁', '戊'])], '  丙丁戊')
stat(j[~j['虎']], '  非虎')
stat(j[j['虎']], '  虎')
stat(j[j['护级'].isin(['甲', '乙', '己']) & ~j['虎']], '  甲乙己·非虎')
stat(j[j['护级'].isin(['丙', '丁', '戊']) & ~j['虎']], '  丙丁戊·非虎')

print('\n===== D. 银唏拆分（可参与区）=====')
y = data[data['五档'] == '银唏']
stat(y, '银唏·全部')
stat(y[y['护级'].isin(['甲', '乙', '己'])], '  甲乙己')
stat(y[y['护级'].isin(['丙', '丁', '戊'])], '  丙丁戊')
stat(y[~y['虎']], '  非虎')
stat(y[y['虎']], '  虎')

print('\n===== E. 空头三档拆分 =====')
for d in ['嘘', '尿', '屎']:
    g = data[data['五档'] == d]
    stat(g, d + '·全部')
    stat(g[g['护级'].isin(['甲', '乙', '己'])], '  甲乙己')
    stat(g[g['护级'].isin(['丙', '丁', '戊'])], '  丙丁戊')

print('\n===== F. 五档 × 周层大局首字母（下周均值% / N万）=====')
piv = data[data['大局'] != ''].pivot_table(index='五档', columns='大局', values='下周涨', aggfunc=['mean', 'count'])
for d in ['金', '银唏', '嘘', '尿', '屎']:
    row = []
    for dj in ['H', 'P', 'Q', 'X', 'Z']:
        g = data[(data['五档'] == d) & (data['大局'] == dj)]
        row.append(f'{dj}:{g["下周涨"].mean():+.2f}%({len(g)/10000:.0f}万)' if len(g) else f'{dj}:—')
    print(f'{d:<5}', '  '.join(row))
