"""映射表(脱敏对照表)的导出与导入。"""

import csv


def save_mapping(rows, path):
    """rows: list[(token, original, type)] -> 写出为 UTF-8 BOM 的 CSV,方便直接用 Excel 打开编辑。"""
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["token", "original", "type"])
        writer.writerows(rows)


def load_mapping(path):
    """读取映射表 CSV,返回 dict[token, original]。"""
    mapping = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            token = (row.get("token") or "").strip()
            original = row.get("original")
            if token and original is not None:
                mapping[token] = original
    return mapping


def load_custom_words(path):
    """读取自定义敏感词表。每行一个词,可选第二列为类型名称(逗号分隔)。
    仅一列时类型默认为"敏感词"。"""
    words = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        for row in reader:
            if not row:
                continue
            word = row[0].strip()
            if not word:
                continue
            type_label = row[1].strip() if len(row) > 1 and row[1].strip() else "敏感词"
            words[word] = type_label
    return words
