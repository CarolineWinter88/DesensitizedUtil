"""数据脱敏工具 - 图形界面(tkinter,随 Python 标准库自带,便于打包为单文件 exe)。"""

import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

from . import detectors, mapping_store, pipeline

FILE_TYPES = [
    ("支持的文档", "*.docx *.xlsx *.xlsm *.csv *.txt"),
    ("Word 文档", "*.docx"),
    ("Excel 表格", "*.xlsx *.xlsm"),
    ("CSV 文件", "*.csv"),
    ("文本文件", "*.txt"),
    ("所有文件", "*.*"),
]


class DesensitizeApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("数据脱敏工具")
        self.geometry("760x640")
        self.minsize(680, 560)

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=8, pady=8)

        self.mask_tab = MaskTab(notebook)
        self.restore_tab = RestoreTab(notebook)
        notebook.add(self.mask_tab, text="脱敏")
        notebook.add(self.restore_tab, text="还原")


class LogMixin:
    def _build_log(self, parent):
        frame = ttk.LabelFrame(parent, text="日志")
        frame.pack(fill="both", expand=True, padx=10, pady=(6, 10))
        self.log_widget = scrolledtext.ScrolledText(frame, height=12, state="disabled", wrap="word")
        self.log_widget.pack(fill="both", expand=True, padx=6, pady=6)

    def log(self, message):
        def _do():
            self.log_widget.configure(state="normal")
            self.log_widget.insert("end", message + "\n")
            self.log_widget.see("end")
            self.log_widget.configure(state="disabled")

        self.after(0, _do)


def _browse_file(entry, filetypes=None):
    path = filedialog.askopenfilename(filetypes=filetypes or [("所有文件", "*.*")])
    if path:
        entry.delete(0, "end")
        entry.insert(0, path)


def _browse_dir(entry):
    path = filedialog.askdirectory()
    if path:
        entry.delete(0, "end")
        entry.insert(0, path)


class MaskTab(ttk.Frame, LogMixin):
    def __init__(self, parent):
        super().__init__(parent)

        file_frame = ttk.LabelFrame(self, text="1. 选择要脱敏的文档 (.docx / .xlsx / .csv / .txt)")
        file_frame.pack(fill="x", padx=10, pady=(10, 6))
        self.input_entry = ttk.Entry(file_frame)
        self.input_entry.pack(side="left", fill="x", expand=True, padx=(8, 4), pady=8)
        ttk.Button(
            file_frame, text="浏览...",
            command=lambda: (_browse_file(self.input_entry, FILE_TYPES), self._sync_output_dir()),
        ).pack(side="left", padx=(0, 8), pady=8)

        type_frame = ttk.LabelFrame(self, text="2. 自动识别的敏感信息类型")
        type_frame.pack(fill="x", padx=10, pady=6)
        self.type_vars = {}
        for i, (key, label) in enumerate(detectors.AUTO_TYPE_CHOICES):
            var = tk.BooleanVar(value=(key != "ID15"))
            chk = ttk.Checkbutton(type_frame, text=label, variable=var)
            chk.grid(row=i // 4, column=i % 4, sticky="w", padx=8, pady=4)
            self.type_vars[key] = var

        custom_frame = ttk.LabelFrame(self, text="3. 自定义敏感词表(可选,如姓名/公司名/项目代号)")
        custom_frame.pack(fill="x", padx=10, pady=6)
        ttk.Label(
            custom_frame,
            text="纯文本文件,每行一个词；也可用逗号加第二列指定类型，如：张三,姓名",
            foreground="#555555",
        ).pack(anchor="w", padx=8, pady=(6, 0))
        row = ttk.Frame(custom_frame)
        row.pack(fill="x", padx=8, pady=(2, 8))
        self.custom_entry = ttk.Entry(row)
        self.custom_entry.pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(row, text="浏览...", command=lambda: _browse_file(self.custom_entry, [("文本/CSV", "*.txt *.csv"), ("所有文件", "*.*")])).pack(side="left")

        out_frame = ttk.LabelFrame(self, text="4. 输出目录")
        out_frame.pack(fill="x", padx=10, pady=6)
        self.output_entry = ttk.Entry(out_frame)
        self.output_entry.pack(side="left", fill="x", expand=True, padx=(8, 4), pady=8)
        ttk.Button(out_frame, text="浏览...", command=lambda: _browse_dir(self.output_entry)).pack(side="left", padx=(0, 8), pady=8)

        ttk.Button(self, text="开始脱敏", command=self._run).pack(padx=10, pady=(4, 4), anchor="e")

        self._build_log(self)

    def _sync_output_dir(self):
        input_path = self.input_entry.get().strip()
        if input_path and not self.output_entry.get().strip():
            self.output_entry.insert(0, os.path.dirname(input_path))

    def _run(self):
        input_path = self.input_entry.get().strip()
        output_dir = self.output_entry.get().strip()
        custom_path = self.custom_entry.get().strip()

        if not input_path:
            messagebox.showwarning("提示", "请先选择要脱敏的文档")
            return
        if not os.path.isfile(input_path):
            messagebox.showerror("错误", "输入文件不存在")
            return
        if not output_dir:
            output_dir = os.path.dirname(input_path)

        enabled_types = {key for key, var in self.type_vars.items() if var.get()}
        allow_id15 = "ID15" in enabled_types

        custom_words = {}
        if custom_path:
            if not os.path.isfile(custom_path):
                messagebox.showerror("错误", "自定义词表文件不存在")
                return
            try:
                custom_words = mapping_store.load_custom_words(custom_path)
            except Exception as exc:
                messagebox.showerror("错误", f"读取自定义词表失败: {exc}")
                return

        if not enabled_types and not custom_words:
            messagebox.showwarning("提示", "请至少勾选一种自动识别类型，或提供自定义词表")
            return

        threading.Thread(
            target=self._worker,
            args=(input_path, output_dir, enabled_types, custom_words, allow_id15),
            daemon=True,
        ).start()

    def _worker(self, input_path, output_dir, enabled_types, custom_words, allow_id15):
        self.log(f"开始处理: {input_path}")
        try:
            result = pipeline.desensitize_file(
                input_path, output_dir, enabled_types,
                custom_words=custom_words, allow_id15=allow_id15,
            )
        except Exception as exc:
            self.log(f"[失败] {exc}")
            self.after(0, lambda: messagebox.showerror("脱敏失败", str(exc)))
            return

        self.log(f"脱敏完成 -> {result.output_path}")
        self.log(f"映射表   -> {result.mapping_path}")
        if result.summary:
            for type_label, count in result.summary.items():
                self.log(f"  {type_label}: {count} 处")
        else:
            self.log("  未发现匹配的敏感内容")
        self.log("提醒：映射表包含还原所需的对应关系，请妥善保管，不要与脱敏文件一起对外分享。\n")

        self.after(
            0,
            lambda: messagebox.showinfo(
                "完成",
                f"脱敏完成！\n\n脱敏文档：\n{result.output_path}\n\n映射表：\n{result.mapping_path}\n\n"
                "请妥善保管映射表，它是还原原文的唯一凭证。",
            ),
        )


class RestoreTab(ttk.Frame, LogMixin):
    def __init__(self, parent):
        super().__init__(parent)

        file_frame = ttk.LabelFrame(self, text="1. 选择已脱敏的文档")
        file_frame.pack(fill="x", padx=10, pady=(10, 6))
        self.input_entry = ttk.Entry(file_frame)
        self.input_entry.pack(side="left", fill="x", expand=True, padx=(8, 4), pady=8)
        ttk.Button(
            file_frame, text="浏览...",
            command=lambda: (_browse_file(self.input_entry, FILE_TYPES), self._sync_output_dir()),
        ).pack(side="left", padx=(0, 8), pady=8)

        map_frame = ttk.LabelFrame(self, text="2. 选择对应的映射表 (.csv)")
        map_frame.pack(fill="x", padx=10, pady=6)
        self.mapping_entry = ttk.Entry(map_frame)
        self.mapping_entry.pack(side="left", fill="x", expand=True, padx=(8, 4), pady=8)
        ttk.Button(map_frame, text="浏览...", command=lambda: _browse_file(self.mapping_entry, [("CSV 映射表", "*.csv"), ("所有文件", "*.*")])).pack(side="left", padx=(0, 8), pady=8)

        out_frame = ttk.LabelFrame(self, text="3. 输出目录")
        out_frame.pack(fill="x", padx=10, pady=6)
        self.output_entry = ttk.Entry(out_frame)
        self.output_entry.pack(side="left", fill="x", expand=True, padx=(8, 4), pady=8)
        ttk.Button(out_frame, text="浏览...", command=lambda: _browse_dir(self.output_entry)).pack(side="left", padx=(0, 8), pady=8)

        ttk.Button(self, text="开始还原", command=self._run).pack(padx=10, pady=(4, 4), anchor="e")

        self._build_log(self)

    def _sync_output_dir(self):
        input_path = self.input_entry.get().strip()
        if input_path and not self.output_entry.get().strip():
            self.output_entry.insert(0, os.path.dirname(input_path))

    def _run(self):
        input_path = self.input_entry.get().strip()
        mapping_path = self.mapping_entry.get().strip()
        output_dir = self.output_entry.get().strip()

        if not input_path or not os.path.isfile(input_path):
            messagebox.showerror("错误", "请选择有效的已脱敏文档")
            return
        if not mapping_path or not os.path.isfile(mapping_path):
            messagebox.showerror("错误", "请选择有效的映射表文件")
            return
        if not output_dir:
            output_dir = os.path.dirname(input_path)

        threading.Thread(
            target=self._worker, args=(input_path, mapping_path, output_dir), daemon=True
        ).start()

    def _worker(self, input_path, mapping_path, output_dir):
        self.log(f"开始还原: {input_path}")
        try:
            result = pipeline.restore_file(input_path, mapping_path, output_dir)
        except Exception as exc:
            self.log(f"[失败] {exc}")
            self.after(0, lambda: messagebox.showerror("还原失败", str(exc)))
            return

        self.log(f"还原完成 -> {result.output_path}")
        self.log(f"共替换 {result.token_count} 个令牌\n")
        self.after(
            0,
            lambda: messagebox.showinfo("完成", f"还原完成！\n\n{result.output_path}"),
        )


def main():
    app = DesensitizeApp()
    app.mainloop()


if __name__ == "__main__":
    main()
