"""Excel (.xlsx) 文档的读取/变换/写出,逐单元格处理字符串内容。"""

from openpyxl import load_workbook


def transform_xlsx(input_path, output_path, transform_fn):
    wb = load_workbook(input_path)
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and cell.value:
                    new_value = transform_fn(cell.value)
                    if new_value != cell.value:
                        cell.value = new_value
    wb.save(output_path)
