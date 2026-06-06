"""IndustryMapper – map policy text to industry codes."""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# ── Industry taxonomy (GB/T 4754 simplified) ──────────────────────────────

_INDUSTRY_TAXONOMY: list[dict] = [
    {"industry_code": "A01", "industry_label": "农业", "terms": ["农业", "种植业", "粮食", "农作物", "种业"]},
    {"industry_code": "A02", "industry_label": "林业", "terms": ["林业", "森林", "木材", "造林"]},
    {"industry_code": "A03", "industry_label": "畜牧业", "terms": ["畜牧", "养殖", "家禽", "牲畜", "饲料"]},
    {"industry_code": "A04", "industry_label": "渔业", "terms": ["渔业", "水产", "养殖", "捕捞"]},
    {"industry_code": "B06", "industry_label": "煤炭开采", "terms": ["煤炭", "煤矿", "采煤"]},
    {"industry_code": "B07", "industry_label": "石油天然气开采", "terms": ["石油", "天然气", "油气", "采油"]},
    {"industry_code": "B08", "industry_label": "黑色金属矿采选", "terms": ["铁矿", "黑色金属", "锰矿", "铬矿"]},
    {"industry_code": "B09", "industry_label": "有色金属矿采选", "terms": ["有色金属", "铜矿", "铝矿", "稀土", "锂矿"]},
    {"industry_code": "C13", "industry_label": "农副食品加工", "terms": ["农副食品", "食品加工", "粮油加工", "饲料加工"]},
    {"industry_code": "C14", "industry_label": "食品制造", "terms": ["食品制造", "食品工业", "乳制品", "饮料"]},
    {"industry_code": "C17", "industry_label": "纺织业", "terms": ["纺织", "服装", "棉纺", "化纤"]},
    {"industry_code": "C21", "industry_label": "家具制造", "terms": ["家具", "木制品"]},
    {"industry_code": "C22", "industry_label": "造纸及纸制品", "terms": ["造纸", "纸制品", "纸浆"]},
    {"industry_code": "C25", "industry_label": "石油加工", "terms": ["炼油", "石油加工", "石化", "炼化"]},
    {"industry_code": "C26", "industry_label": "化学原料及化学制品", "terms": ["化工", "化学原料", "化学制品", "化肥", "农药"]},
    {"industry_code": "C27", "industry_label": "医药制造", "terms": ["医药", "制药", "生物药", "中药", "化学药", "医疗器械"]},
    {"industry_code": "C28", "industry_label": "化学纤维制造", "terms": ["化学纤维", "化纤", "涤纶", "锦纶"]},
    {"industry_code": "C29", "industry_label": "橡胶和塑料制品", "terms": ["橡胶", "塑料", "轮胎"]},
    {"industry_code": "C30", "industry_label": "非金属矿物制品", "terms": ["水泥", "玻璃", "陶瓷", "建材", "非金属"]},
    {"industry_code": "C31", "industry_label": "黑色金属冶炼", "terms": ["钢铁", "炼钢", "轧钢", "黑色金属冶炼"]},
    {"industry_code": "C32", "industry_label": "有色金属冶炼", "terms": ["铝冶炼", "铜冶炼", "有色金属冶炼", "电解铝"]},
    {"industry_code": "C33", "industry_label": "金属制品", "terms": ["金属制品", "钢结构", "五金"]},
    {"industry_code": "C34", "industry_label": "通用设备制造", "terms": ["通用设备", "机械", "机床", "锅炉"]},
    {"industry_code": "C35", "industry_label": "专用设备制造", "terms": ["专用设备", "工程机械", "矿山机械", "农业机械"]},
    {"industry_code": "C36", "industry_label": "汽车制造", "terms": ["汽车", "新能源汽车", "电动车", "整车", "零部件"]},
    {"industry_code": "C37", "industry_label": "铁路船舶航空航天", "terms": ["铁路", "船舶", "航空航天", "飞机", "高铁", "轨道交通"]},
    {"industry_code": "C38", "industry_label": "电气机械及器材", "terms": ["电气", "电机", "电池", "光伏设备", "风电设备", "输变电"]},
    {"industry_code": "C39", "industry_label": "计算机通信电子", "terms": ["计算机", "通信", "电子", "半导体", "芯片", "集成电路", "5G", "手机"]},
    {"industry_code": "C40", "industry_label": "仪器仪表", "terms": ["仪器仪表", "测量", "检测设备", "传感器"]},
    {"industry_code": "D44", "industry_label": "电力热力", "terms": ["电力", "发电", "供电", "热力", "电网", "火电", "水电", "核电"]},
    {"industry_code": "D45", "industry_label": "燃气", "terms": ["燃气", "天然气供应", "城市燃气"]},
    {"industry_code": "D46", "industry_label": "水供应", "terms": ["自来水", "供水", "水务"]},
    {"industry_code": "E47", "industry_label": "房屋建筑", "terms": ["房屋建筑", "住宅", "房地产", "商品房"]},
    {"industry_code": "E48", "industry_label": "土木工程建筑", "terms": ["土木工程", "基础设施", "公路", "桥梁", "隧道", "水利"]},
    {"industry_code": "F51", "industry_label": "批发业", "terms": ["批发", "贸易", "商品流通"]},
    {"industry_code": "F52", "industry_label": "零售业", "terms": ["零售", "商业", "超市", "电商", "消费"]},
    {"industry_code": "G53", "industry_label": "铁路运输", "terms": ["铁路运输", "铁路货运", "铁路客运"]},
    {"industry_code": "G54", "industry_label": "道路运输", "terms": ["道路运输", "公路运输", "物流", "货运"]},
    {"industry_code": "G55", "industry_label": "水上运输", "terms": ["水上运输", "航运", "港口", "海运"]},
    {"industry_code": "G56", "industry_label": "航空运输", "terms": ["航空运输", "民航", "机场"]},
    {"industry_code": "G59", "industry_label": "仓储业", "terms": ["仓储", "物流园区", "冷链"]},
    {"industry_code": "H61", "industry_label": "住宿业", "terms": ["住宿", "酒店", "宾馆", "民宿"]},
    {"industry_code": "H62", "industry_label": "餐饮业", "terms": ["餐饮", "饭店", "食品服务"]},
    {"industry_code": "I63", "industry_label": "电信广播", "terms": ["电信", "广播", "电视", "通信", "互联网", "宽带"]},
    {"industry_code": "I64", "industry_label": "信息技术服务", "terms": ["信息技术", "软件", "互联网服务", "云计算", "大数据", "人工智能", "数字化"]},
    {"industry_code": "J66", "industry_label": "货币金融服务", "terms": ["银行", "货币", "信贷", "存款"]},
    {"industry_code": "J67", "industry_label": "资本市场服务", "terms": ["证券", "股票", "债券", "基金", "资本市场"]},
    {"industry_code": "J68", "industry_label": "保险业", "terms": ["保险", "寿险", "财险", "再保险"]},
    {"industry_code": "K70", "industry_label": "房地产业", "terms": ["房地产", "物业管理", "地产开发", "土地"]},
    {"industry_code": "L72", "industry_label": "商务服务业", "terms": ["商务服务", "咨询", "法律", "会计", "广告"]},
    {"industry_code": "M73", "industry_label": "研究与试验发展", "terms": ["研发", "科研", "试验", "技术创新", "基础研究"]},
    {"industry_code": "M74", "industry_label": "专业技术服务业", "terms": ["专业技术", "检测", "检验", "认证"]},
    {"industry_code": "N77", "industry_label": "生态保护和环境治理", "terms": ["生态", "环保", "环境治理", "污染治理", "碳"]},
    {"industry_code": "N78", "industry_label": "公共设施管理", "terms": ["公共设施", "市政", "城市基础设施", "环卫"]},
    {"industry_code": "O80", "industry_label": "居民服务业", "terms": ["居民服务", "家政", "养老", "托育"]},
    {"industry_code": "P82", "industry_label": "教育", "terms": ["教育", "学校", "培训", "教学"]},
    {"industry_code": "Q83", "industry_label": "卫生", "terms": ["卫生", "医疗", "医院", "健康"]},
    {"industry_code": "R85", "industry_label": "新闻出版", "terms": ["新闻", "出版", "媒体", "报刊"]},
    {"industry_code": "R86", "industry_label": "广播影视", "terms": ["广播", "影视", "电影", "电视"]},
    {"industry_code": "R87", "industry_label": "文化艺术", "terms": ["文化", "艺术", "文创", "博物馆"]},
    {"industry_code": "S90", "industry_label": "社会保障", "terms": ["社保", "社会保障", "养老保险", "医疗保险"]},
]


class IndustryMapper:
    """Map policy text to industry codes.

    Supports: all_industries, cross_industry, unknown as special codes.
    """

    def map_industries(self, text: str, title: str) -> list[dict]:
        """Map text to industry codes.

        Returns a list of:
        {
            "industry_code": "C39",
            "industry_label": "计算机通信电子",
            "score": 0.6,
            "matched_terms": ["半导体", "芯片"],
            "evidence_ids": []
        }
        """
        combined = f"{title}\n{text}"
        results: list[dict] = []

        # Check for all_industries / cross_industry indicators
        if _is_all_industries(combined):
            return [{
                "industry_code": "all_industries",
                "industry_label": "全部行业",
                "score": 1.0,
                "matched_terms": ["各行业", "所有行业"],
                "evidence_ids": [],
            }]

        for entry in _INDUSTRY_TAXONOMY:
            matched = [term for term in entry["terms"] if term in combined]
            if matched:
                score = len(matched) / len(entry["terms"])
                results.append({
                    "industry_code": entry["industry_code"],
                    "industry_label": entry["industry_label"],
                    "score": round(score, 3),
                    "matched_terms": matched,
                    "evidence_ids": [],
                })

        # If multiple industries matched, add cross_industry tag
        if len(results) >= 3:
            results.append({
                "industry_code": "cross_industry",
                "industry_label": "跨行业",
                "score": 0.7,
                "matched_terms": [r["industry_label"] for r in results[:3]],
                "evidence_ids": [],
            })

        # Sort by score descending
        results.sort(key=lambda r: r["score"], reverse=True)

        # If nothing matched
        if not results:
            results.append({
                "industry_code": "unknown",
                "industry_label": "未知行业",
                "score": 0.0,
                "matched_terms": [],
                "evidence_ids": [],
            })

        return results


def _is_all_industries(text: str) -> bool:
    """Check if the text indicates the policy applies to all industries."""
    all_indicators = ["各行业", "所有行业", "全行业", "各行各业", "各领域"]
    return any(ind in text for ind in all_indicators)
