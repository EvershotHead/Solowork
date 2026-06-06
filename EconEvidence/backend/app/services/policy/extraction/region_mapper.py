"""RegionMapper – map policy text to region codes."""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# ── Region taxonomy ───────────────────────────────────────────────────────

_REGION_TAXONOMY: list[dict] = [
    # National level
    {"region_code": "CN", "canonical_name": "全国", "region_type": "national", "terms": ["全国", "全国范围", "全国性", "全国统一"]},

    # Provincial-level regions (selected)
    {"region_code": "BJ", "canonical_name": "北京市", "region_type": "province", "terms": ["北京", "北京市", "京"]},
    {"region_code": "SH", "canonical_name": "上海市", "region_type": "province", "terms": ["上海", "上海市", "沪"]},
    {"region_code": "GD", "canonical_name": "广东省", "region_type": "province", "terms": ["广东", "广东省", "粤"]},
    {"region_code": "JS", "canonical_name": "江苏省", "region_type": "province", "terms": ["江苏", "江苏省", "苏"]},
    {"region_code": "ZJ", "canonical_name": "浙江省", "region_type": "province", "terms": ["浙江", "浙江省", "浙"]},
    {"region_code": "SD", "canonical_name": "山东省", "region_type": "province", "terms": ["山东", "山东省", "鲁"]},
    {"region_code": "SC", "canonical_name": "四川省", "region_type": "province", "terms": ["四川", "四川省", "川", "蜀"]},
    {"region_code": "HB", "canonical_name": "湖北省", "region_type": "province", "terms": ["湖北", "湖北省", "鄂"]},
    {"region_code": "HN", "canonical_name": "湖南省", "region_type": "province", "terms": ["湖南", "湖南省", "湘"]},
    {"region_code": "HE", "canonical_name": "河北省", "region_type": "province", "terms": ["河北", "河北省", "冀"]},
    {"region_code": "FJ", "canonical_name": "福建省", "region_type": "province", "terms": ["福建", "福建省", "闽"]},
    {"region_code": "AH", "canonical_name": "安徽省", "region_type": "province", "terms": ["安徽", "安徽省", "皖"]},
    {"region_code": "LN", "canonical_name": "辽宁省", "region_type": "province", "terms": ["辽宁", "辽宁省", "辽"]},
    {"region_code": "JL", "canonical_name": "吉林省", "region_type": "province", "terms": ["吉林", "吉林省"]},
    {"region_code": "HLJ", "canonical_name": "黑龙江省", "region_type": "province", "terms": ["黑龙江", "黑龙江省", "黑"]},
    {"region_code": "JX", "canonical_name": "江西省", "region_type": "province", "terms": ["江西", "江西省", "赣"]},
    {"region_code": "HEN", "canonical_name": "河南省", "region_type": "province", "terms": ["河南", "河南省", "豫"]},
    {"region_code": "GX", "canonical_name": "广西壮族自治区", "region_type": "province", "terms": ["广西", "广西壮族自治区", "桂"]},
    {"region_code": "HAN", "canonical_name": "海南省", "region_type": "province", "terms": ["海南", "海南省", "琼"]},
    {"region_code": "CQ", "canonical_name": "重庆市", "region_type": "province", "terms": ["重庆", "重庆市", "渝"]},
    {"region_code": "GZ", "canonical_name": "贵州省", "region_type": "province", "terms": ["贵州", "贵州省", "黔"]},
    {"region_code": "YN", "canonical_name": "云南省", "region_type": "province", "terms": ["云南", "云南省", "滇"]},
    {"region_code": "XZ", "canonical_name": "西藏自治区", "region_type": "province", "terms": ["西藏", "西藏自治区", "藏"]},
    {"region_code": "SN", "canonical_name": "陕西省", "region_type": "province", "terms": ["陕西", "陕西省", "陕", "秦"]},
    {"region_code": "GS", "canonical_name": "甘肃省", "region_type": "province", "terms": ["甘肃", "甘肃省", "甘"]},
    {"region_code": "QH", "canonical_name": "青海省", "region_type": "province", "terms": ["青海", "青海省", "青"]},
    {"region_code": "NX", "canonical_name": "宁夏回族自治区", "region_type": "province", "terms": ["宁夏", "宁夏回族自治区", "宁"]},
    {"region_code": "XJ", "canonical_name": "新疆维吾尔自治区", "region_type": "province", "terms": ["新疆", "新疆维吾尔自治区", "新"]},
    {"region_code": "NM", "canonical_name": "内蒙古自治区", "region_type": "province", "terms": ["内蒙古", "内蒙古自治区", "蒙"]},
    {"region_code": "TJ", "canonical_name": "天津市", "region_type": "province", "terms": ["天津", "天津市", "津"]},

    # Special economic zones / zones
    {"region_code": "SEZ", "canonical_name": "经济特区", "region_type": "special_zone", "terms": ["经济特区", "特区"]},
    {"region_code": "FTZ", "canonical_name": "自由贸易试验区", "region_type": "special_zone", "terms": ["自贸区", "自由贸易试验区", "自由贸易港"]},
    {"region_code": "Xiongan", "canonical_name": "雄安新区", "region_type": "special_zone", "terms": ["雄安", "雄安新区"]},
    {"region_code": "GBA", "canonical_name": "粤港澳大湾区", "region_type": "special_zone", "terms": ["粤港澳大湾区", "大湾区", "粤港澳"]},
    {"region_code": "YRD", "canonical_name": "长三角", "region_type": "special_zone", "terms": ["长三角", "长江三角洲"]},
    {"region_code": "BTH", "canonical_name": "京津冀", "region_type": "special_zone", "terms": ["京津冀", "首都经济圈"]},
    {"region_code": "YREB", "canonical_name": "长江经济带", "region_type": "special_zone", "terms": ["长江经济带"]},

    # Regional groupings
    {"region_code": "EAST", "canonical_name": "东部地区", "region_type": "region_group", "terms": ["东部地区", "东部"]},
    {"region_code": "CENTRAL", "canonical_name": "中部地区", "region_type": "region_group", "terms": ["中部地区", "中部"]},
    {"region_code": "WEST", "canonical_name": "西部地区", "region_type": "region_group", "terms": ["西部地区", "西部"]},
    {"region_code": "NORTHEAST", "canonical_name": "东北地区", "region_type": "region_group", "terms": ["东北地区", "东北"]},
]


class RegionMapper:
    """Map policy text to region codes.

    Identifies geographic scope of policies using keyword matching.
    """

    def map_regions(self, text: str, title: str) -> list[dict]:
        """Map text to region codes.

        Returns a list of:
        {
            "region_code": "GD",
            "canonical_name": "广东省",
            "region_type": "province",
            "score": 0.6,
            "matched_terms": ["广东"],
            "evidence_ids": []
        }
        """
        combined = f"{title}\n{text}"
        results: list[dict] = []

        for entry in _REGION_TAXONOMY:
            matched = [term for term in entry["terms"] if term in combined]
            if matched:
                # Avoid single-char matches that are too ambiguous (e.g. "青", "宁")
                # unless longer forms also matched
                filtered = [t for t in matched if len(t) > 1]
                if not filtered and len(matched) == 1 and len(matched[0]) == 1:
                    # Single-char match: require the full name to be present too
                    full_name = entry["canonical_name"]
                    if full_name not in combined:
                        continue
                    filtered = matched

                if filtered:
                    score = len(filtered) / len(entry["terms"])
                    results.append({
                        "region_code": entry["region_code"],
                        "canonical_name": entry["canonical_name"],
                        "region_type": entry["region_type"],
                        "score": round(score, 3),
                        "matched_terms": filtered,
                        "evidence_ids": [],
                    })

        # Sort by score descending, with special zones and national first
        def _sort_key(r: dict) -> tuple:
            type_priority = {"national": 0, "special_zone": 1, "region_group": 2, "province": 3}
            return (type_priority.get(r["region_type"], 9), -r["score"])

        results.sort(key=_sort_key)

        # If nothing matched, default to national
        if not results:
            results.append({
                "region_code": "CN",
                "canonical_name": "全国",
                "region_type": "national",
                "score": 0.3,
                "matched_terms": [],
                "evidence_ids": [],
            })

        return results
