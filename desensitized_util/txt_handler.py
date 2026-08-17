"""纯文本文件的读取/变换/写出。"""


def _read_text(path):
    for encoding in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with open(path, encoding=encoding) as f:
                return f.read(), encoding
        except (UnicodeDecodeError, UnicodeError):
            continue
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read(), "utf-8"


def transform_txt(input_path, output_path, transform_fn):
    text, encoding = _read_text(input_path)
    new_text = transform_fn(text)
    write_encoding = "utf-8" if encoding == "utf-8-sig" else encoding
    with open(output_path, "w", encoding=write_encoding, newline="") as f:
        f.write(new_text)
