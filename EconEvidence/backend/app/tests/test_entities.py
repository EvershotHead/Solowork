"""Test entity extraction – dictionary, company suffix, stock code, normalization."""

import json
import pytest
from pathlib import Path

from app.services.entities.dictionary import DictionaryEntry, EntityDictionary
from app.services.entities.entity_extractor import DictionaryEntityExtractor
from app.services.entities.normalization import EntityNormalizer


def _build_test_dictionary(tmp_path: Path) -> EntityDictionary:
    """Build a test entity dictionary with sample entries."""
    dict_data = {
        "entries": [
            {
                "name": "国务院",
                "entity_type": "government_agency",
                "normalized_name": "国务院",
                "aliases": ["State Council"],
            },
            {
                "name": "中国人民银行",
                "entity_type": "government_agency",
                "normalized_name": "中国人民银行",
                "aliases": ["央行", "PBOC"],
            },
            {
                "name": "中国",
                "entity_type": "country",
                "normalized_name": "中国",
                "aliases": ["中华人民共和国", "PRC"],
            },
            {
                "name": "美国",
                "entity_type": "country",
                "normalized_name": "美国",
                "aliases": ["美利坚合众国", "USA"],
            },
            {
                "name": "产业政策",
                "entity_type": "academic_concept",
                "normalized_name": "产业政策",
                "aliases": ["industrial policy"],
            },
            {
                "name": "供应链",
                "entity_type": "academic_concept",
                "normalized_name": "供应链",
                "aliases": ["supply chain"],
            },
        ]
    }

    dict_file = tmp_path / "test_dict.json"
    dict_file.write_text(json.dumps(dict_data, ensure_ascii=False), encoding="utf-8")

    dictionary = EntityDictionary()
    dictionary.load_file(dict_file)
    return dictionary


class TestGovernmentAgencyRecognition:
    """Test recognition of Chinese government agencies."""

    def test_government_agency_recognition(self, tmp_path):
        dictionary = _build_test_dictionary(tmp_path)
        extractor = DictionaryEntityExtractor(dictionary)

        text = "国务院发布了新的经济政策，中国人民银行也对此作出回应。"
        mentions = extractor.extract(text)

        # Should find 国务院 and 中国人民银行
        agency_mentions = [m for m in mentions if m.entity_type == "government_agency"]
        agency_texts = [m.mention_text for m in agency_mentions]
        assert "国务院" in agency_texts
        assert "中国人民银行" in agency_texts

    def test_alias_recognition(self, tmp_path):
        dictionary = _build_test_dictionary(tmp_path)
        extractor = DictionaryEntityExtractor(dictionary)

        text = "央行决定下调利率。"
        mentions = extractor.extract(text)

        # Should find 央行 as alias for 中国人民银行
        agency_mentions = [m for m in mentions if m.entity_type == "government_agency"]
        assert len(agency_mentions) >= 1
        assert any(m.normalized_name == "中国人民银行" for m in agency_mentions)


class TestCompanySuffixRecognition:
    """Test recognition of company names with Chinese suffixes."""

    def test_company_suffix_recognition(self, tmp_path):
        dictionary = EntityDictionary()  # Empty dictionary, rely on rules
        extractor = DictionaryEntityExtractor(dictionary)

        text = "华为技术有限公司和腾讯科技股份有限公司签署了合作协议。"
        mentions = extractor.extract(text)

        company_mentions = [m for m in mentions if m.entity_type == "company"]
        assert len(company_mentions) >= 2
        company_texts = [m.mention_text for m in company_mentions]
        assert any("华为技术有限公司" in t for t in company_texts)
        assert any("腾讯科技股份有限公司" in t for t in company_texts)

    def test_limited_company_recognition(self, tmp_path):
        dictionary = EntityDictionary()
        extractor = DictionaryEntityExtractor(dictionary)

        text = "阿里巴巴有限公司发布了年度报告。"
        mentions = extractor.extract(text)

        company_mentions = [m for m in mentions if m.entity_type == "company"]
        assert len(company_mentions) >= 1
        assert any("阿里巴巴有限公司" in m.mention_text for m in company_mentions)


class TestCountryRegionRecognition:
    """Test recognition of countries and regions."""

    def test_country_region_recognition(self, tmp_path):
        dictionary = _build_test_dictionary(tmp_path)
        extractor = DictionaryEntityExtractor(dictionary)

        text = "中国和美国的贸易关系持续发展。"
        mentions = extractor.extract(text)

        country_mentions = [m for m in mentions if m.entity_type == "country"]
        country_texts = [m.mention_text for m in country_mentions]
        assert "中国" in country_texts
        assert "美国" in country_texts


class TestAcademicConceptRecognition:
    """Test recognition of academic concepts."""

    def test_academic_concept_recognition(self, tmp_path):
        dictionary = _build_test_dictionary(tmp_path)
        extractor = DictionaryEntityExtractor(dictionary)

        text = "产业政策对供应链的影响是经济学研究的重要课题。"
        mentions = extractor.extract(text)

        concept_mentions = [m for m in mentions if m.entity_type == "academic_concept"]
        concept_texts = [m.mention_text for m in concept_mentions]
        assert "产业政策" in concept_texts
        assert "供应链" in concept_texts


class TestStockCodeRecognition:
    """Test recognition of stock codes like 000001.SZ, 600519.SH."""

    def test_stock_code_recognition(self, tmp_path):
        dictionary = EntityDictionary()
        extractor = DictionaryEntityExtractor(dictionary)

        text = "贵州茅台(600519.SH)和平安银行(000001.SZ)今日股价上涨。"
        mentions = extractor.extract(text)

        stock_mentions = [m for m in mentions if m.entity_type == "stock_code"]
        assert len(stock_mentions) >= 2
        stock_texts = [m.mention_text for m in stock_mentions]
        assert "600519.SH" in stock_texts
        assert "000001.SZ" in stock_texts

        # Check metadata
        for m in stock_mentions:
            if m.mention_text == "600519.SH":
                assert m.metadata["exchange"] == "SH"
                assert m.metadata["market"] == "上海证券交易所"
            elif m.mention_text == "000001.SZ":
                assert m.metadata["exchange"] == "SZ"
                assert m.metadata["market"] == "深圳证券交易所"


class TestEntityNormalization:
    """Test entity name normalization."""

    def test_entity_normalization(self):
        # Basic normalization
        assert EntityNormalizer.normalize_name("华为技术有限公司") == "华为技术有限公司"

        # Full-width to half-width
        result = EntityNormalizer.normalize_name("ＡＢＣ公司")
        assert "abc" in result

        # Whitespace normalization
        result = EntityNormalizer.normalize_name("  华为  技术  有限公司  ")
        assert result == "华为 技术 有限公司"

        # Empty string
        assert EntityNormalizer.normalize_name("") == ""

    def test_strip_company_suffix(self):
        result = EntityNormalizer.strip_company_suffix("华为技术有限公司")
        assert result == "华为技术"

        result = EntityNormalizer.strip_company_suffix("腾讯股份有限公司")
        assert result == "腾讯"

        result = EntityNormalizer.strip_company_suffix("非公司名称")
        assert result == "非公司名称"

    def test_is_same_entity(self):
        # Exact match
        assert EntityNormalizer.is_same_entity("华为", "华为") is True

        # Same after normalization
        assert EntityNormalizer.is_same_entity("华为技术有限公司", "华为有限公司") is True

        # Different entities
        assert EntityNormalizer.is_same_entity("华为", "腾讯") is False


class TestDictionaryLoading:
    """Test entity dictionary loading from files."""

    def test_dictionary_loading(self, tmp_path):
        dictionary = _build_test_dictionary(tmp_path)

        assert len(dictionary.entries) >= 6

        # Lookup by name
        entry = dictionary.lookup("国务院")
        assert entry is not None
        assert entry.entity_type == "government_agency"

        # Lookup by alias (case-insensitive)
        entry = dictionary.lookup("PBOC")
        assert entry is not None
        assert entry.normalized_name == "中国人民银行"

        # Lookup non-existent
        entry = dictionary.lookup("不存在的实体")
        assert entry is None

    def test_get_entries_by_type(self, tmp_path):
        dictionary = _build_test_dictionary(tmp_path)

        agencies = dictionary.get_entries_by_type("government_agency")
        assert len(agencies) >= 2

        countries = dictionary.get_entries_by_type("country")
        assert len(countries) >= 2

    def test_get_all_names(self, tmp_path):
        dictionary = _build_test_dictionary(tmp_path)

        names = dictionary.get_all_names()
        assert "国务院" in names
        assert "央行" in names  # alias
        assert "中国" in names

    def test_load_from_directory(self, tmp_path):
        dict_dir = tmp_path / "dictionaries"
        dict_dir.mkdir()

        # Create multiple dictionary files
        for i, entries in enumerate([
            [{"name": "实体A", "entity_type": "test", "normalized_name": "实体A"}],
            [{"name": "实体B", "entity_type": "test", "normalized_name": "实体B"}],
        ]):
            data = {"entries": entries}
            f = dict_dir / f"dict_{i}.json"
            f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

        dictionary = EntityDictionary(dictionary_path=dict_dir)
        assert len(dictionary.entries) >= 2
