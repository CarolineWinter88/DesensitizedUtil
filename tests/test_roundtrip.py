"""脱敏 + 还原的端到端回环测试(txt/docx/xlsx/csv)。直接用 python 运行即可,无需 pytest。"""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from docx import Document
from openpyxl import Workbook

from desensitized_util import pipeline

TMP = "/tmp/desensitize_selftest"
if os.path.exists(TMP):
    shutil.rmtree(TMP)
os.makedirs(TMP)

ENABLED = {"PHONE", "ID18", "EMAIL", "BANK", "IP", "LANDLINE"}
CUSTOM = {"张三": "姓名", "极密项目代号ABC": "项目代号"}

# ---------- txt ----------
txt_path = os.path.join(TMP, "sample.txt")
txt_content = (
    "客户张三，手机号13812345678，身份证号110101199003077835，\n"
    "邮箱 zhangsan@example.com，银行卡6222021234567890123，\n"
    "IP地址192.168.1.100，座机010-12345678。\n"
    "涉及极密项目代号ABC，请勿外传。同一个人张三出现两次应复用同一令牌。"
)
with open(txt_path, "w", encoding="utf-8") as f:
    f.write(txt_content)

res = pipeline.desensitize_file(txt_path, TMP, ENABLED, custom_words=CUSTOM)
print("=== TXT 脱敏结果 ===")
with open(res.output_path, encoding="utf-8") as f:
    masked = f.read()
print(masked)
print("summary:", res.summary)
assert "张三" not in masked
assert "13812345678" not in masked
assert masked.count("[姓名1]") == 2, "同一原文应复用同一令牌"

rres = pipeline.restore_file(res.output_path, res.mapping_path, TMP)
with open(rres.output_path, encoding="utf-8") as f:
    restored = f.read()
assert restored == txt_content, "TXT 还原后应与原文完全一致"
print("TXT 回环通过\n")

# ---------- docx ----------
docx_path = os.path.join(TMP, "sample.docx")
doc = Document()
doc.add_paragraph("联系人：张三，电话13812345678。")
p = doc.add_paragraph()
r1 = p.add_run("身份证：110101")
r2 = p.add_run("199003077835")
table = doc.add_table(rows=1, cols=2)
table.rows[0].cells[0].text = "邮箱"
table.rows[0].cells[1].text = "zhangsan@example.com"
doc.save(docx_path)

res = pipeline.desensitize_file(docx_path, TMP, ENABLED, custom_words=CUSTOM)
masked_doc = Document(res.output_path)
masked_text = "\n".join(p.text for p in masked_doc.paragraphs)
masked_text += "\n" + masked_doc.tables[0].rows[0].cells[1].text
print("=== DOCX 脱敏结果 ===")
print(masked_text)
assert "张三" not in masked_text
assert "13812345678" not in masked_text
assert "110101199003077835" not in masked_text
assert "zhangsan@example.com" not in masked_text

rres = pipeline.restore_file(res.output_path, res.mapping_path, TMP)
restored_doc = Document(rres.output_path)
restored_text = "\n".join(p.text for p in restored_doc.paragraphs)
restored_text += "\n" + restored_doc.tables[0].rows[0].cells[1].text
assert "张三" in restored_text
assert "13812345678" in restored_text
assert "110101199003077835" in restored_text
assert "zhangsan@example.com" in restored_text
print("DOCX 回环通过\n")

# ---------- xlsx ----------
xlsx_path = os.path.join(TMP, "sample.xlsx")
wb = Workbook()
ws = wb.active
ws["A1"] = "姓名"
ws["B1"] = "手机号"
ws["A2"] = "张三"
ws["B2"] = "13812345678"
ws["A3"] = "李四"
ws["B3"] = "13900001111"
wb.save(xlsx_path)

res = pipeline.desensitize_file(xlsx_path, TMP, ENABLED, custom_words=CUSTOM)
from openpyxl import load_workbook

masked_wb = load_workbook(res.output_path)
masked_ws = masked_wb.active
print("=== XLSX 脱敏结果 ===")
for row in masked_ws.iter_rows(values_only=True):
    print(row)
assert masked_ws["A2"].value == "[姓名1]"
assert masked_ws["B2"].value != "13812345678"
assert masked_ws["A3"].value == "李四"  # 未在自定义词表中，不处理
assert masked_ws["B3"].value != "13900001111"

rres = pipeline.restore_file(res.output_path, res.mapping_path, TMP)
restored_wb = load_workbook(rres.output_path)
restored_ws = restored_wb.active
assert restored_ws["A2"].value == "张三"
assert restored_ws["B2"].value == "13812345678"
assert restored_ws["B3"].value == "13900001111"
print("XLSX 回环通过\n")

# ---------- csv ----------
csv_path = os.path.join(TMP, "sample.csv")
with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
    f.write("姓名,手机号\n张三,13812345678\n李四,13900001111\n")

res = pipeline.desensitize_file(csv_path, TMP, ENABLED, custom_words=CUSTOM)
with open(res.output_path, encoding="utf-8-sig") as f:
    print("=== CSV 脱敏结果 ===")
    print(f.read())

rres = pipeline.restore_file(res.output_path, res.mapping_path, TMP)
with open(rres.output_path, encoding="utf-8-sig") as f:
    restored_csv = f.read()
assert "张三" in restored_csv and "13812345678" in restored_csv
print("CSV 回环通过\n")

# ---------- ID/银行卡混淆场景 ----------
from desensitized_util.detectors import classify_numstr

assert classify_numstr("110101199003077835") == "ID18"  # 合法出生日期
assert classify_numstr("110101199013077835") == "BANK"  # 月份13不合法->按银行卡处理
assert classify_numstr("6222021234567890123") == "BANK"  # 20位数字超出NUMSTR正则(15-18+X)，交给独立测试
print("ID/银行卡分类通过\n")

print("全部自测通过 ✅")
