"""串联 检测/脱敏/还原 与 各文档格式处理器,提供供 GUI/CLI 调用的高层接口。"""

import os

from . import mapping_store, txt_handler, csv_handler, docx_handler, xlsx_handler
from .masker import MaskEngine
from .restorer import Restorer

SUPPORTED_EXTS = {".txt", ".csv", ".docx", ".xlsx", ".xlsm"}

_DISPATCH = {
    ".txt": txt_handler.transform_txt,
    ".csv": csv_handler.transform_csv,
    ".docx": docx_handler.transform_docx,
    ".xlsx": xlsx_handler.transform_xlsx,
    ".xlsm": xlsx_handler.transform_xlsx,
}


def _ext_of(path):
    return os.path.splitext(path)[1].lower()


def _check_supported(path):
    ext = _ext_of(path)
    if ext not in SUPPORTED_EXTS:
        raise ValueError(
            f"暂不支持的文件类型: {ext or '(无扩展名)'}，目前支持: "
            + ", ".join(sorted(SUPPORTED_EXTS))
        )
    return ext


class DesensitizeResult:
    def __init__(self, output_path, mapping_path, summary):
        self.output_path = output_path
        self.mapping_path = mapping_path
        self.summary = summary


class RestoreResult:
    def __init__(self, output_path, token_count):
        self.output_path = output_path
        self.token_count = token_count


def desensitize_file(
    input_path,
    output_dir,
    enabled_types,
    custom_words=None,
    allow_id15=False,
):
    """对单个文档执行脱敏,输出 <文件名>_脱敏.<ext> 与 <文件名>_映射表.csv。"""
    ext = _check_supported(input_path)
    os.makedirs(output_dir, exist_ok=True)

    base = os.path.splitext(os.path.basename(input_path))[0]
    output_path = os.path.join(output_dir, f"{base}_脱敏{ext}")
    mapping_path = os.path.join(output_dir, f"{base}_映射表.csv")

    engine = MaskEngine(enabled_types, custom_words=custom_words, allow_id15=allow_id15)
    transform = _DISPATCH[ext]
    transform(input_path, output_path, engine.process_text)

    mapping_store.save_mapping(engine.mapping_rows(), mapping_path)
    return DesensitizeResult(output_path, mapping_path, engine.summary())


def restore_file(input_path, mapping_path, output_dir):
    """根据映射表把脱敏文档还原为原文,输出 <文件名>_还原.<ext>。"""
    ext = _check_supported(input_path)
    os.makedirs(output_dir, exist_ok=True)

    mapping = mapping_store.load_mapping(mapping_path)
    if not mapping:
        raise ValueError("映射表为空或格式不正确，无法还原")

    base = os.path.splitext(os.path.basename(input_path))[0]
    output_path = os.path.join(output_dir, f"{base}_还原{ext}")

    restorer = Restorer(mapping)
    transform = _DISPATCH[ext]
    transform(input_path, output_path, restorer.process_text)

    return RestoreResult(output_path, len(mapping))
