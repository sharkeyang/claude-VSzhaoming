# -*- coding: utf-8 -*-
"""验证：益盟操盘线公式的 VBA 化简式 与 原始公式 是否完全等价。
原始：F = SLOPE(C,21)*20 + C（直接线性回归算斜率）
化简：F = (3*C*21 - SUMC21)/110（只用滚动和）
对比 F/FF/F1/F2/F3/CPSX/CPBX 全部输出。
"""
import csv, glob, math

def load_close(fp, col=1, maxrows=None):
    closes = []
    with open(fp, encoding='gbk') as f:
        r = csv.reader(f); next(r)
        for row in r:
            try:
                closes.append(float(row[col]))
            except Exception:
                continue
            if maxrows and len(closes) >= maxrows:
                break
    return closes

# ---------- 原始公式：直接算 SLOPE 线性回归 ----------
def slope_naive(C, t, N):
    """对 C[t-N+1..t] 做 x=0..N-1 线性回归斜率"""
    xs = list(range(N))
    xbar = sum(xs) / N
    y = C[t - N + 1: t + 1]
    ybar = sum(y) / N
    num = sum((xs[i] - xbar) * (y[i] - ybar) for i in range(N))
    den = sum((xs[i] - xbar) ** 2 for i in range(N))
    return num / den

def ema_series(src, N):
    """标准 EMA，alpha=2/(N+1)，用前 N 个的 SMA 作种子"""
    alpha = 2.0 / (N + 1)
    out = [None] * len(src)
    # 种子：第一个有效点的 SMA
    seed = sum(src[:N]) / N
    out[N - 1] = seed
    for t in range(N, len(src)):
        out[t] = out[t - 1] + alpha * (src[t] - out[t - 1])
    return out

def dma_series(src, a):
    """DMA(src,a): out[t]=a*src[t]+(1-a)*out[t-1]，种子=out[0]=src[0]"""
    out = [None] * len(src)
    out[0] = src[0]
    for t in range(1, len(src)):
        out[t] = a * src[t] + (1 - a) * out[t - 1]
    return out

def compute_naive(C):
    """益盟原始公式"""
    n = len(C)
    F = [None] * n
    for t in range(20, n):  # 需要21根
        F[t] = slope_naive(C, t, 21) * 20 + C[t]
    FF = dma_series(F, 0.8) if False else None
    # DMA 从 F 有效起点开始
    Fv = [x if x is not None else 0.0 for x in F]
    FF_full = dma_series(Fv, 0.8)
    F1 = ema_series(Fv, 5)
    F2 = ema_series(Fv, 10)
    F3 = ema_series(Fv, 21)
    CPSX = ema_series(Fv, 42)
    CPBX = ema_series(C, 2)
    return F, FF_full, F1, F2, F3, CPSX, CPBX

# ---------- 化简式：双滚动和 + 递推 ----------
def compute_simplified(C):
    n = len(C)
    N = 21
    xbar = (N - 1) / 2.0          # 10
    Sxx = N * (N * N - 1) / 12.0  # 770
    F = [None] * n
    sumC = sum(C[:N])             # ΣC
    sumXC = sum(i * C[i] for i in range(N))  # Σx·C (x=0..N-1, 对齐 t=N-1)
    F[N - 1] = (sumXC - xbar * sumC) / Sxx * 20 + C[N - 1]
    for t in range(N, n):
        # 窗口右移增量式：sumXC(t+1)=sumXC(t)-sumC(t)+C_out+(N-1)*C_in
        C_out = C[t - N]
        C_in = C[t]
        sumXC = sumXC - sumC + C_out + (N - 1) * C_in
        sumC = sumC - C_out + C_in
        F[t] = (sumXC - xbar * sumC) / Sxx * 20 + C[t]
    Fv = [x if x is not None else 0.0 for x in F]
    FF = dma_series(Fv, 0.8)
    F1 = ema_series(Fv, 5)
    F2 = ema_series(Fv, 10)
    F3 = ema_series(Fv, 21)
    CPSX = ema_series(Fv, 42)
    CPBX = ema_series(C, 2)
    return F, FF, F1, F2, F3, CPSX, CPBX

def main():
    fp = sorted(glob.glob('昭明算展/谕组日/谕组日_*.csv'))[0]
    C = load_close(fp, col=1)
    names = ['F', 'FF', 'F1', 'F2', 'F3', 'CPSX', 'CPBX']
    naive = compute_naive(C)
    simp = compute_simplified(C)
    out = ['文件: ' + fp, '收盘价点数: %d' % len(C), '']
    out.append('%-6s %-14s %-14s %-12s' % ('变量', '原始公式末值', '化简式末值', '最大绝对差'))
    maxdiff_all = 0.0
    for i, nm in enumerate(names):
        a = naive[i]; b = simp[i]
        diffs = [abs(a[t] - b[t]) for t in range(len(C)) if a[t] is not None and b[t] is not None]
        md = max(diffs) if diffs else 0.0
        maxdiff_all = max(maxdiff_all, md)
        out.append('%-6s %-14.6f %-14.6f %-12.3e' % (nm, a[-1], b[-1], md))
    out.append('')
    out.append('全变量最大绝对差: %.3e' % maxdiff_all)
    out.append('结论: ' + ('完全等价（差<1e-6，浮点误差级）' if maxdiff_all < 1e-6 else '不一致，需检查'))
    open('____temp/仓日类研究/验证_操盘线等价.txt', 'w', encoding='utf-8').write('\n'.join(out))
    print('ok')

if __name__ == '__main__':
    main()
