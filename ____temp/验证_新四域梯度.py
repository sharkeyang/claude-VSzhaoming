# -*- coding: utf-8 -*-
"""
验证：新四域梯度（多长去掉 WXZB>0）+ 金+丙丁戊子集收益
数据：昭明算展/谕组周/谕组周_*.csv（5218只，GBK，65列）
口径：
  旧四域 = CSV 四域周 列（VBA：多长=ZC>0∧CD>0∧ZB>0；多被=ZC>0其余；空长=三线全负；空看=其余）
  新四域 = 2×2：多长=ZC>0∧CD>0；多被=ZC>0∧CD≤0；空看=ZC≤0∧CD>0；空长=ZC≤0∧CD≤0
  护级 = 护型[1]（甲乙丙丁戊己）；虎 = AB周<0 且 ZB周<0（四态虎）
  指标：下周涨幅均值 / 下周≥3%概率 / 下周中位 / 未来4周累计均值 / 未来8周累计均值 / 8周>0概率
"""
import io, os, glob, sys
import pandas as pd

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '昭明算展', '谕组周')
NEED = ['主期', '周涨', '护型', 'ZA周', 'ZB周', 'ZC周', 'CD周', 'AB周', '四域']

files = sorted(glob.glob(os.path.join(SRC, '谕组周_*.csv')))
print(f'文件数: {len(files)}')

parts = []
bad = 0
for fp in files:
    try:
        df = pd.read_csv(fp, encoding='gbk', dtype=str, engine='c')
        if df.shape[1] != 65:
            bad += 1
            continue
        df = df[NEED].copy()
        df['周涨'] = pd.to_numeric(df['周涨'], errors='coerce')
        for c in ['ZA周', 'ZB周', 'ZC周', 'CD周', 'AB周']:
            df[c] = pd.to_numeric(df[c], errors='coerce')
        df = df.dropna(subset=['周涨', 'ZC周', 'CD周', 'ZB周', 'AB周'])
        # 按日期排序（已升序，保险再排）
        df = df.sort_values('主期', kind='stable').reset_index(drop=True)
        s = df['周涨']
        df['下周涨'] = s.shift(-1)
        df['涨4周'] = sum(s.shift(-k) for k in range(1, 5))
        df['涨8周'] = sum(s.shift(-k) for k in range(1, 9))
        # 护级：护型第2字符（a甲↗上1.I → 甲）
        df['护级'] = df['护型'].str[1].where(df['护型'].str.len() >= 2, '')
        # 新四域 2×2
        zc, cd = df['ZC周'] > 0, df['CD周'] > 0
        df['新四域'] = '?'
        df.loc[zc & cd, '新四域'] = '多长'
        df.loc[zc & ~cd, '新四域'] = '多被'
        df.loc[~zc & cd, '新四域'] = '空看'
        df.loc[~zc & ~cd, '新四域'] = '空长'
        # 虎（四态：AB<0 且 ZB<0）
        df['虎'] = (df['AB周'] < 0) & (df['ZB周'] < 0)
        parts.append(df[['下周涨', '涨4周', '涨8周', '护级', '四域', '新四域', '虎']])
    except Exception as e:
        bad += 1
print(f'坏文件: {bad}')

data = pd.concat(parts, ignore_index=True)
data = data.dropna(subset=['下周涨'])
print(f'总样本: {len(data):,} 周\n')


def stat(g, label):
    n = len(g)
    nx = g['下周涨']
    n4 = g['涨4周'].dropna()
    n8 = g['涨8周'].dropna()
    print(f'{label:<14} N={n:>9,}  下周均值={nx.mean():+.3f}%  下周≥3%={100*(nx>=3).mean():5.2f}%  '
          f'中位={nx.median():+.3f}%  4周均值={n4.mean():+.3f}%  8周均值={n8.mean():+.3f}%  8周>0={100*(n8>0).mean():5.2f}%')


print('===== A. 旧四域（对基准：记忆中梯度10.8pp，多长下周≥3%≈55.8%）=====')
for d in ['多长', '多被', '空看', '空长']:
    stat(data[data['四域'] == d], '旧·' + d)

print('\n===== B. 新四域 2×2（多长=ZC>0∧CD>0，去掉ZB门槛）=====')
for d in ['多长', '多被', '空看', '空长']:
    stat(data[data['新四域'] == d], '新·' + d)

print('\n===== C. 新多长拆分：甲乙己(ZB>0) vs 丙丁戊(ZB≤0) =====')
nm = data[data['新四域'] == '多长']
stat(nm, '新多长·全部')
for hj in ['甲', '乙', '己', '丙', '丁', '戊']:
    stat(nm[nm['护级'] == hj], '  ' + hj)
jyj = nm[nm['护级'].isin(['甲', '乙', '己'])]
cdw = nm[nm['护级'].isin(['丙', '丁', '戊'])]
stat(jyj, '  甲乙己合计')
stat(cdw, '  丙丁戊合计')

print('\n===== D. 新多长按虎拆分（方法周A退出条件=ZC<0或(ZC>0且虎)）=====')
stat(nm[~nm['虎']], '  新多长·非虎')
stat(nm[nm['虎']], '  新多长·虎')

print('\n===== E. 对照：旧多长 vs 新多长 =====')
stat(data[data['四域'] == '多长'], '旧多长')

print('\n===== F. 新多被拆分（ZC>0∧CD≤0：银唏）=====')
nb = data[data['新四域'] == '多被']
stat(nb, '新多被·全部')
stat(nb[nb['护级'].isin(['甲', '乙', '己'])], '  甲乙己')
stat(nb[nb['护级'].isin(['丙', '丁', '戊'])], '  丙丁戊')
