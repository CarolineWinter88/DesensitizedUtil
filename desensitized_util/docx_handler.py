"""Word (.docx) 文档的读取/变换/写出。

按段落整体文本做替换,再把结果写回第一个 run、清空其余 run,
这样可以正确处理"敏感词被拆到多个 run 里"的常见情况,
代价是段落内的局部字符格式(如某几个字加粗)会被合并为第一个 run 的格式,
但段落级别的样式(对齐、间距等)和表格结构保持不变。
"""

from docx import Document


def _iter_paragraphs(doc):
    for p in doc.paragraphs:
        yield p
    for table in doc.tables:
        yield from _iter_table_paragraphs(table)
    for section in doc.sections:
        for part in (section.header, section.footer):
            for p in part.paragraphs:
                yield p


def _iter_table_paragraphs(table):
    for row in table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                yield p
            for nested in cell.tables:
                yield from _iter_table_paragraphs(nested)


def _apply_to_paragraph(paragraph, transform_fn):
    original = "".join(run.text for run in paragraph.runs)
    if not original:
        return
    new_text = transform_fn(original)
    if new_text == original:
        return
    if paragraph.runs:
        paragraph.runs[0].text = new_text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.text = new_text


def transform_docx(input_path, output_path, transform_fn):
    doc = Document(input_path)
    for paragraph in _iter_paragraphs(doc):
        _apply_to_paragraph(paragraph, transform_fn)
    doc.save(output_path)
