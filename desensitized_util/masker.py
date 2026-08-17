"""脱敏核心引擎:识别敏感内容,替换为带类型前缀的令牌,并记录映射关系。"""

from . import detectors


class MaskEngine:
    def __init__(self, enabled_types, custom_words=None, allow_id15=False):
        """
        enabled_types: 需要自动识别的类型集合,如 {'PHONE','EMAIL',...}
        custom_words: dict[str, str],自定义敏感词 -> 类型名称(用于令牌前缀)
        allow_id15: 是否识别旧版 15 位身份证号
        """
        self.enabled_types = set(enabled_types)
        self.custom_words = custom_words or {}
        self.allow_id15 = allow_id15
        self.regex = detectors.build_regex(self.enabled_types, self.custom_words)

        self.mapping = {}  # original -> token,同一原文复用同一令牌
        self.counters = {}  # type_label -> 下一个序号
        self.records = []  # (token, original, type_label) 列表,顺序即首次出现顺序

    def _get_token(self, original, type_label):
        if original in self.mapping:
            return self.mapping[original]
        seq = self.counters.get(type_label, 0) + 1
        self.counters[type_label] = seq
        token = f"[{type_label}{seq}]"
        self.mapping[original] = token
        self.records.append((token, original, type_label))
        return token

    def process_text(self, text):
        if not text or not self.regex:
            return text

        def _sub(m):
            gd = m.groupdict()
            if gd.get("CUSTOM") is not None:
                word = gd["CUSTOM"]
                type_label = self.custom_words.get(word, "敏感词")
                return self._get_token(word, type_label)
            if gd.get("EMAIL") is not None:
                return self._get_token(gd["EMAIL"], "邮箱")
            if gd.get("IP") is not None:
                return self._get_token(gd["IP"], "IP")
            if gd.get("LANDLINE") is not None:
                return self._get_token(gd["LANDLINE"], "座机")
            if gd.get("PHONE") is not None:
                return self._get_token(gd["PHONE"], "手机号")
            if gd.get("NUMSTR") is not None:
                s = gd["NUMSTR"]
                kind = detectors.classify_numstr(s, self.allow_id15)
                if kind is None:
                    return s
                label = "身份证" if kind in ("ID18", "ID15") else "银行卡"
                return self._get_token(s, label)
            return m.group(0)

        return self.regex.sub(_sub, text)

    def mapping_rows(self):
        """返回 (token, original, type) 列表,用于导出映射表。"""
        return list(self.records)

    def summary(self):
        """按类型统计替换次数。"""
        result = {}
        for _token, _original, type_label in self.records:
            result[type_label] = result.get(type_label, 0) + 1
        return result
