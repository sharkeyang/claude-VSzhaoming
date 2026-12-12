# -*- coding: utf-8 -*-
"""严格独立验证：操盘线公式 vs 第三方基准。
基准1: numpy.polyfit 算 SLOPE（完全独立于我的实现）
基准2: 通达信标准 EMA/DMA 定义（EMA[0]=X[0], alpha=2/(N+1); DMA[0]=X[0]）
对比我的增量式 F/FF/F1/F2/F3/CPSX/CPBX。
"""
import csv, glob
import numpy as np

def load_close(fp, col=1):
    out = []
    with open(fp, encoding='gbk') as f:
        r = csv.reader(f); next(r)
        for row in r:
            try: out.append(float(row[col]))
            except Exception: pass
    return out

# ---- 基准1: polyfit 斜率 ----
def slope_polyfit(C, t, N):
    x = np.arange(N, dtype=float)
    y = np.asarray(C[t - N + 1: t + 1], dtype=float)
    return np.polyfit(x, y, 1)[0]   # 一次项系数=斜率

# ---- 基准2: 通达信标准 EMA/DMA ----
def tdx_ema(X, N):
    """通达信 EMA: EMA[0]=X[0], EMA[i]=(2*X[i]+(N-1)*EMA[i-1])/(N+1)"""
    a = 2.0 / (N + 1)
    out = np.empty(len(X)); out[0] = X[0]
    for i in range(1, len(X)):
        out[i] = a * X[i] + (1 - a) * out[i - 1]
    return out

def tdx_dma(X, A):
    """通达信 DMA: DMA[0]=X[0], DMA[i]=A*X[i]+(1-A)*DMA[i-1]"""
    out = np.empty(len(X)); out[0] = X[0]
    for i in range(1, len(X)):
        out[i] = A * X[i] + (1 - A) * out[i - 1]
    return out

def main():
    fp = sorted(glob.glob('昭明算展/谕组日/谕组日_*.csv'))[0]
    C = load_close(fp, 1)
    n = len(C); N = 21
    C = np.asarray(C, dtype=float)

    # ===== 基准线（polyfit + tdx EMA/DMA）=====
    F_base = np.empty(n)
    for t in range(N - 1, n):
        F_base[t] = slope_polyfit(C, t, N) * 20 + C[t]
    F_base[:N - 1] = F_base[N - 1]  # 前面填同值，避免 NaN 影响后续 EMA
    FF_b = tdx_dma(F_base, 0.8)
    F1_b = tdx_ema(F_base, 5)
    F2_b = tdx_ema(F_base, 10)
    F3_b = tdx_ema(F_base, 21)
    CPSX_b = tdx_ema(F_base, 42)
    CPBX_b = tdx_ema(C, 2)

    # ===== 我的增量式 =====
    xbar = (N - 1) / 2.0; Sxx = N * (N * N - 1) / 12.0
    F_my = np.empty(n)
    sumC = C[:N].sum(); sumXC = (np.arange(N) * C[:N]).sum()
    F_my[N - 1] = (sumXC - xbar * sumC) / Sxx * 20 + C[N - 1]
    for t in range(N, n):
        Cout = C[t - N]; Cin = C[t]
        sumXC = sumXC - sumC + Cout + (N - 1) * Cin
        sumC = sumC - Cout + Cin
        F_my[t] = (sumXC - xbar * sumC) / Sxx * 20 + C[t]
    F_my[:N - 1] = F_my[N - 1]
    FF_m = tdx_dma(F_my, 0.8)
    F1_m = tdx_ema(F_my, 5)
    F2_m = tdx_ema(F_my, 10)
    F3_m = tdx_ema(F_my, 21)
    CPSX_m = tdx_ema(F_my, 42)
    CPBX_m = tdx_ema(C, 2)

    names = ['F', 'FF', 'F1', 'F2', 'F3', 'CPSX', 'CPBX']
    base = [F_base, FF_b, F1_b, F2_b, F3_b, CPSX_b, CPBX_b]
    mine = [F_my, FF_m, F1_m, F2_m, F3_m, CPSX_m, CPBX_m]
    lines = ['严格独立验证（基准=polyfit+通达信EMA/DMA）', '文件 %s  点数 %d' % (fp, n), '',
             '%-6s %-16s %-16s %-12s' % ('变量', '基准末值', '增量式末值', '最大绝对差')]
    md_all = 0.0
    for nm, b, m in zip(names, base, mine):
        md = float(np.max(np.abs(b - m)))
        md_all = max(md_all, md)
        lines.append('%-6s %-16.6f %-16.6f %-12.3e' % (nm, b[-1], m[-1], md))
    lines += ['', '全变量最大绝对差: %.3e' % md_all,
              '结论: ' + ('完全等价(<1e-6)' if md_all < 1e-6 else '不一致')]
    open('____temp/仓日类研究/验证_操盘线_独立.txt', 'w', encoding='utf-8').write('\n'.join(lines))
    print('ok')

if __name__ == '__main__':
    main()
