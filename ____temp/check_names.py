# -*- coding: utf-8 -*-
# 只读检查 xlsm 中的 definedNames（资金汇总 Name）
import zipfile, re, shutil, sys, os

src = r"d:\@VSwork\VS昭明计划VBA优化\昭明计划VS优化.xlsm"
tmp = os.path.join(os.environ.get('TEMP', r'C:\Temp'), 'zm_names_check.xlsm')
shutil.copy(src, tmp)

z = zipfile.ZipFile(tmp)
xml = z.read('xl/workbook.xml').decode('utf-8', errors='replace')

m = re.search(r'<definedNames>(.*?)</definedNames>', xml, re.S)
if not m:
    print("NO definedNames section")
    sys.exit(0)

block = m.group(1)
names = re.findall(r'<definedName[^>]*name="([^"]+)"[^>]*>(.*?)</definedName>', block, re.S)
print("total definedNames:", len(names))

targets = ['ZJ', 'ZF', 'Z', 'ZW']
print("---- 资金相关 Name ----")
for n, v in names:
    if any(n.startswith(p) for p in ['ZJ', 'ZF', 'ZW']) or '总资产' in n or '可用' in n or '市值' in n:
        # localSheetId present => sheet-scoped
        scoped = re.search(r'<definedName[^>]*name="' + re.escape(n) + r'"[^>]*localSheetId', block)
        print(f"{n}  =>  {v[:60]}  {'[SHEET-SCOPED]' if scoped else '[workbook]'}")

print("---- all names containing '总资产' or '可用' or '市值' (any prefix) ----")
for n, v in names:
    if ('总资产' in n) or ('可用' in n) or ('市值' in n):
        print(f"{n}  =>  {v[:60]}")
