# DesensitizedUtil 数据脱敏工具

给一份文档（Word / Excel / CSV / txt），自动把里面的敏感信息（手机号、身份证号、邮箱、银行卡号、姓名……）
替换成 `[类型+序号]` 这样的令牌（例如 `[手机号1]`、`[姓名1]`），同时生成一张**映射表**记录"令牌 ↔ 原文"的对应关系。

- 你可以自己打开脱敏后的文档手动核对/替换；
- 也可以直接用本工具的"还原"功能，配合映射表一键把令牌还原成原文。

同一个原文在整篇文档中出现多次，会复用同一个令牌，保证脱敏后的文档内部逻辑一致。

## 支持的文档格式

`.docx`（Word）、`.xlsx` / `.xlsm`（Excel）、`.csv`、`.txt`

> PDF 未支持：PDF 很难在保留原始排版的前提下做原地编辑，如需处理 PDF，建议先另存为 Word 再用本工具处理。

## 敏感信息怎么识别

两种方式可以同时使用：

1. **自动识别常见类型**（正则规则）：手机号、身份证号（18 位，含日期合法性校验；15 位旧版身份证可手动勾选）、
   邮箱、银行卡号、IP 地址、座机电话。
   - 18 位数字会先按身份证规则校验中间 8 位是否是合法出生日期，校验不通过则按银行卡号处理；
     无法确认类型的数字串不会被处理（宁可漏掉，不误伤正常数据）。
2. **自定义词表**：姓名、公司名、项目代号这类自由文本，正则很难准确识别，建议自己列一份词表交给工具做精确替换。
   词表是纯文本文件，一行一个词；也可以用逗号加第二列指定类型，类型会作为令牌前缀，例如：

   ```
   张三,姓名
   李四,姓名
   某某科技有限公司,公司名
   ```

   参考示例：[`examples/sample_words.txt`](examples/sample_words.txt)

## 输出内容

脱敏一次会生成两个文件（默认放在与原文件相同的目录）：

- `<文件名>_脱敏.<ext>`：替换后的文档
- `<文件名>_映射表.csv`：令牌与原文的对照表（`token,original,type` 三列，UTF-8 BOM 编码，可直接用 Excel 打开）

**映射表是把脱敏文档还原成原文的唯一凭证，请单独妥善保管，不要和脱敏后的文档放在一起对外发送。**

还原时选择"脱敏后的文档 + 对应的映射表"，工具会输出 `<文件名>_还原.<ext>`。

## 在 Windows 上使用（exe）

### 方式一：从 GitHub Actions 下载已构建好的 exe

本仓库配置了 `.github/workflows/build-windows.yml`，每次推送代码都会在 `windows-latest` 上自动打包。
打开仓库的 **Actions** 页面 → 选择最新一次 `Build Windows EXE` 的运行记录 → 在 Artifacts 里下载
`DesensitizedUtil-windows-exe`，解压后得到 `DesensitizedUtil.exe`，双击即可运行，无需安装 Python。

> 说明：本次开发是在 Linux 容器里完成的，无法在这里直接产出原生 Windows exe，所以用 CI 在真正的 Windows
> 环境里构建。这是保证 exe 能在 Win10/11 上正常运行的最稳妥方式。

### 方式二：在自己的 Windows 电脑上本地打包

1. 安装 [Python 3.9+](https://www.python.org/downloads/)（安装时勾选 "Add python.exe to PATH"）；
2. 双击运行仓库根目录的 `build_win.bat`；
3. 打包完成后，exe 在 `dist\DesensitizedUtil.exe`。

## 直接用源码运行（不打包）

```bash
pip install -r requirements.txt
python app.py
```

## 界面说明

- **脱敏** 标签页：选文档 → 勾选要自动识别的类型 → （可选）选自定义词表 → 选输出目录 → 开始脱敏。
- **还原** 标签页：选脱敏后的文档 → 选映射表 CSV → 选输出目录 → 开始还原。

## 已知限制

- 不支持 PDF、doc（旧版 Word 二进制格式）。
- 姓名等自由文本不做自动识别（Chinese NER 需要额外的模型/依赖，为保持 exe 轻量未内置），
  请通过自定义词表处理。
- Word 文档按段落整体替换：如果一个敏感词被拆在同一段落的多个"运行(run)"里（比如中途改过字体/加粗），
  替换后该段落的局部字符格式会合并为段落里第一个 run 的格式；段落级样式（对齐、间距等）和表格结构不受影响。

## 项目结构

```
desensitized_util/
  detectors.py     # 正则识别规则 + 身份证/银行卡分类
  masker.py         # 脱敏引擎：识别 -> 生成令牌 -> 记录映射
  restorer.py        # 还原引擎：令牌 -> 原文
  mapping_store.py    # 映射表 / 自定义词表的读写
  txt_handler.py       # .txt 处理
  csv_handler.py        # .csv 处理
  docx_handler.py        # .docx 处理
  xlsx_handler.py         # .xlsx 处理
  pipeline.py               # 串联以上模块，供 GUI 调用
  gui.py                     # tkinter 图形界面
app.py                        # GUI 入口（PyInstaller 打包目标）
tests/test_roundtrip.py        # 脱敏+还原回环测试
```

跑测试：

```bash
python tests/test_roundtrip.py
```
