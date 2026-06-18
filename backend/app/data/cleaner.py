"""数据清洗器 — 使用本地模型做数据预处理和清洗"""

import re

from app.models.router import router


class DataCleaner:
    """金融数据清洗 — 格式化、去噪、实体抽取"""

    @staticmethod
    def clean_html(html: str) -> str:
        """去除 HTML 标签"""
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html, "lxml")
        for tag in soup(["script", "style"]):
            tag.decompose()
        return soup.get_text(separator="\n", strip=True)

    @staticmethod
    def clean_financial_text(text: str) -> str:
        """清洗金融文本 — 去除无关内容"""
        # 去除多余空白
        text = re.sub(r"\s+", " ", text)
        # 去除特殊字符 (保留中英文、数字、标点)
        text = re.sub(r"[^一-鿿\w\s.,;:!?()（）%％￥$¥\-\+/=<>]", "", text)
        return text.strip()

    @staticmethod
    def extract_numbers(text: str) -> list[dict]:
        """提取文本中的数字和指标"""
        patterns = [
            # 百分比
            (r"([\d.]+)\s*%", "percentage"),
            # 金额 (亿/万/元)
            (r"([\d.]+)\s*(亿|万|元|美元|人民币)", "amount"),
            # PE/PB/ROE等
            (r"(PE|PB|ROE|ROA|EPS)\s*[:：=]?\s*([\d.\-+]+)", "financial_metric"),
        ]

        results = []
        for pattern, metric_type in patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                results.append(
                    {
                        "type": metric_type,
                        "value": match.group(),
                        "position": match.start(),
                    }
                )
        return results

    async def extract_financial_entities(self, text: str) -> dict:
        """使用本地模型抽取金融实体"""
        # 先用规则提取数字指标
        rule_based = self.extract_numbers(text)

        # 再用模型做 NER
        model_entities = await router.extract_entities(text)

        return {
            "rule_based_metrics": rule_based,
            "model_entities": model_entities,
            "cleaned_text": self.clean_financial_text(text),
        }

    async def analyze_news_sentiment(self, news_text: str) -> dict:
        """分析新闻情感"""
        return await router.sentiment(news_text)

    async def summarize_article(self, text: str, max_length: int = 200) -> str:
        """摘要"""
        return await router.summarize(text, max_length)


# 全局单例
cleaner = DataCleaner()
