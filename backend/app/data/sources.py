"""数据源配置 — 定义所有可用的金融数据来源"""

from dataclasses import dataclass, field


@dataclass
class DataSource:
    name: str
    type: str  # "api" | "web" | "pdf"
    url_template: str
    description: str
    requires_proxy: bool = False
    headers: dict = field(default_factory=dict)


# 金融数据源配置
DATA_SOURCES = {
    # ─── A股数据 ──────────────────────────────
    "sina_realtime": DataSource(
        name="新浪实时行情",
        type="api",
        url_template="https://hq.sinajs.cn/list={symbol}",
        description="A股实时行情数据",
    ),
    "eastmoney_news": DataSource(
        name="东方财富新闻",
        type="web",
        url_template="https://search.eastmoney.com/search?m=1&t=1&k={keyword}",
        description="A股相关财经新闻",
    ),
    "eastmoney_finance": DataSource(
        name="东方财富财务数据",
        type="web",
        url_template="https://emweb.securities.eastmoney.com/PC_HSF10/FinanceSummary/Index?type=web&code={symbol}",
        description="A股财务报表摘要",
    ),
    # ─── 美股数据 ──────────────────────────────
    "sec_edgar": DataSource(
        name="SEC EDGAR",
        type="web",
        url_template="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}&type=10-K",
        description="美国上市公司财报",
        requires_proxy=True,
        headers={"User-Agent": "FinMultiAgent/1.0 (research@example.com)"},
    ),
    "yahoo_finance": DataSource(
        name="Yahoo Finance",
        type="api",
        url_template="https://query1.finance.yahoo.com/v8/finance/chart/{symbol}",
        description="美股行情数据",
        requires_proxy=True,
    ),
    # ─── 宏观数据 ──────────────────────────────
    "sina_macro": DataSource(
        name="新浪宏观经济",
        type="web",
        url_template="https://finance.sina.com.cn/mac/",
        description="宏观经济指标 (CPI, PMI, GDP等)",
    ),
    "pbc": DataSource(
        name="人民银行",
        type="web",
        url_template="http://www.pbc.gov.cn/diaochatongjisi/116219/index.html",
        description="央行货币政策、利率数据",
    ),
    # ─── 行业研究 ──────────────────────────────
    "eastmoney_report": DataSource(
        name="东方财富研报",
        type="web",
        url_template="https://data.eastmoney.com/report/stock.jshtml?stock={symbol}",
        description="券商研报",
    ),
}


def get_source(name: str) -> DataSource | None:
    return DATA_SOURCES.get(name)


def list_sources() -> list[DataSource]:
    return list(DATA_SOURCES.values())
