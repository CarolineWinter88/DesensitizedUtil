"""还原引擎:根据映射表把令牌替换回原文。"""

import re


class Restorer:
    def __init__(self, mapping):
        """mapping: dict[str, str],token -> original。"""
        self.mapping = mapping
        tokens = sorted(mapping.keys(), key=len, reverse=True)
        if tokens:
            pattern = "|".join(re.escape(t) for t in tokens)
            self.regex = re.compile(pattern)
        else:
            self.regex = None

    def process_text(self, text):
        if not text or not self.regex:
            return text
        return self.regex.sub(lambda m: self.mapping[m.group(0)], text)
