# -*- coding: utf-8 -*-
"""
验证：势型六标签（金银唏嘘屎尿）拆分收益——ZD 维度是否增加区分度
背景：新四域 = 势型六标签归组（金→多长，银唏→多被，嘘尿→空看，屎→空长）
问题：银 vs 唏、嘘 vs 尿 的收益差异是否显著（即 WXZD 是否有区分价值）
"""
import os, glob, re
import pandas as pd

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '昭明算展', '谕组周')
NEED = ['主期', '周涨', '周势型(WXCD护型)']
files = sorted(glob.glob(os.path.join(SRC, '谕组周_*.csv')))
print(f'文件数: {len(files)}')

parts = []
bad = 0
pat = re.compile(r'[金银唏嘘屎尿]')
for fp in files:
    try:
        df = pd.read_csv(fp, encoding='gbk', dtype=str, engine='c')
        df = df[NEED].copy()
        df['周涨'] = pd.to_numeric(df['周涨'], errors='coerce')
        m = df['周势型(WXCD护型)'].fillna('').map(lambda s: (pat.search(s) or [None]) and (pat.search(s).group(0) if pat.search(s) else ''))
        df['势型'] = m
        df = df.dropna(subset=['周涨'])
        df = df[df['势型'] != '']
        df = df.sort_values('主期', kind='stable').reset_index(drop=True)
        s = df['周涨']
        df['下周涨'] = s.shift(-1)
        df['涨4周'] = sum(s.shift(-k) for k in range(1, 5))
        df['涨8周'] = sum(s.shift(-k) for k in range(1, 9))
        parts.append(df[['下周涨', '涨4周', '涨8周', '势型']])
    except Exception:
        bad += 1
print(f'坏文件: {bad}')

data = pd.concat(parts, ignore_index=True)
data = data.dropna(subset=['下周涨'])
print(f'总样本: {len(data):,} 周\n')


def stat(g, label):
    n = len(g)
    if n == 0:
        print(f'{label:<8} N=0')
        return
    nx, n4, n8 = g['下周涨'], g['涨4周'].dropna(), g['涨8周'].dropna()
    print(f'{label:<10} N={n:>9,}  下周均值={nx.mean():+.3f}%  下周≥3%={100*(nx>=3).mean():5.2f}%  '
          f'中位={nx.median():+.3f}%  4周={n4.mean():+.3f}%  8周={n8.mean():+.3f}%  8周>0={100*(n8>0).mean():5.2f}%')


print('===== 势型六标签全表 =====')
for t in ['金', '银', '唏', '嘘', '尿', '屎']:
    stat(data[data['势型'] == t], t)

print('\n===== 关键拆分1：多被内部（ZC>0∧CD≤0）银 vs 唏（只差 ZD）=====')
stat(data[data['势型'] == '银'], '银(价>JD)')
stat(data[data['势型'] == '唏'], '唏(JC≤价≤JD)')

print('\n===== 关键拆分2：空看内部（ZC≤0∧CD>0）嘘 vs 尿（只差 ZD）=====')
stat(data[data['势型'] == '嘘'], '嘘(价≥JD)')
stat(data[data['势型'] == '尿'], '尿(价<JD)')
