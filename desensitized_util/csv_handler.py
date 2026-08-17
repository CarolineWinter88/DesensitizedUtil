"""CSV 文件的读取/变换/写出,按单元格处理避免误伤分隔符/引号结构。"""

import csv


def _read_rows(path):
    for encoding in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with open(path, newline="", encoding=encoding) as f:
                return list(csv.reader(f)), encoding
        except (UnicodeDecodeError, UnicodeError):
            continue
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        return list(csv.reader(f)), "utf-8"


def transform_csv(input_path, output_path, transform_fn):
    rows, encoding = _read_rows(input_path)
    write_encoding = "utf-8-sig" if encoding == "utf-8-sig" else encoding
    new_rows = [[transform_fn(cell) for cell in row] for row in rows]
    with open(output_path, "w", newline="", encoding=write_encoding) as f:
        writer = csv.writer(f)
        writer.writerows(new_rows)
