"""常见敏感信息的正则识别规则。"""

import re
from calendar import monthrange

PHONE_RE = r"1[3-9]\d{9}"
EMAIL_RE = r"[A-Za-z0-9_.+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+"
IP_RE = (
    r"(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}"
    r"(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
)
LANDLINE_RE = r"0\d{2,3}-\d{7,8}"
# 覆盖身份证号 / 银行卡号候选的数字串,具体归类由 classify_numstr 结合
# 出生日期合法性等规则进一步判断:
#   - 18 位身份证候选(末位可为校验位 X)
#   - 15~19 位纯数字(旧版身份证 / 各类银行卡号)
NUMSTR_RE = r"(?:\d{17}[\dXx]|\d{15,19})"

# 界面展示用的类型名称
TYPE_LABELS = {
    "PHONE": "手机号",
    "EMAIL": "邮箱",
    "IP": "IP",
    "LANDLINE": "座机",
    "ID18": "身份证",
    "ID15": "身份证",
    "BANK": "银行卡",
}

# GUI 中"自动识别类型"复选框对应的选项
AUTO_TYPE_CHOICES = [
    ("PHONE", "手机号"),
    ("ID18", "身份证(18位)"),
    ("ID15", "身份证(15位,旧版)"),
    ("EMAIL", "邮箱"),
    ("BANK", "银行卡号"),
    ("IP", "IP地址"),
    ("LANDLINE", "座机电话"),
]


def _is_valid_id_date(digits8: str) -> bool:
    """校验身份证号中间 8 位是否为合法的出生日期 (yyyymmdd)。"""
    try:
        year = int(digits8[0:4])
        month = int(digits8[4:6])
        day = int(digits8[6:8])
    except ValueError:
        return False
    if year < 1900 or year > 2030:
        return False
    if month < 1 or month > 12:
        return False
    try:
        max_day = monthrange(year, month)[1]
    except Exception:
        return False
    return 1 <= day <= max_day


def classify_numstr(s: str, allow_id15: bool = False):
    """将一段 15~19 位数字串归类为 ID18 / ID15 / BANK,无法确认则返回 None。"""
    if re.fullmatch(r"\d{17}[\dXx]", s):
        if _is_valid_id_date(s[6:14]):
            return "ID18"
        if re.fullmatch(r"\d{18}", s):
            return "BANK"
        return None
    if re.fullmatch(r"\d{15}", s):
        return "ID15" if allow_id15 else None
    if re.fullmatch(r"\d{16,19}", s):
        return "BANK"
    return None


def build_regex(enabled_types, custom_words):
    """根据勾选的自动识别类型 + 自定义词表,构建一个用于 finditer 的组合正则。"""
    parts = []
    if custom_words:
        words = sorted(custom_words.keys(), key=len, reverse=True)
        escaped = "|".join(re.escape(w) for w in words if w)
        if escaped:
            parts.append(f"(?P<CUSTOM>{escaped})")
    if "EMAIL" in enabled_types:
        parts.append(f"(?P<EMAIL>{EMAIL_RE})")
    if "IP" in enabled_types:
        parts.append(rf"(?<!\d)(?P<IP>{IP_RE})(?!\d)")
    if "LANDLINE" in enabled_types:
        parts.append(rf"(?<!\d)(?P<LANDLINE>{LANDLINE_RE})(?!\d)")
    if "PHONE" in enabled_types:
        parts.append(rf"(?<!\d)(?P<PHONE>{PHONE_RE})(?!\d)")
    if enabled_types & {"ID18", "ID15", "BANK"}:
        parts.append(rf"(?<!\d)(?P<NUMSTR>{NUMSTR_RE})(?!\d)")
    if not parts:
        return None
    return re.compile("|".join(parts))
