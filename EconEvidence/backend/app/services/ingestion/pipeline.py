"""IngestionPipeline – main entry point for document ingestion."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.ids import JOB_PREFIX, generate_id
from app.models.ingestion import IngestionJob
from app.repositories.document_repository import DocumentRepository
from app.repositories.evidence_repository import EvidenceRepository
from app.repositories.ingestion_repository import IngestionRepository
from app.services.ingestion.deduplicator import Deduplicator
from app.services.ingestion.file_ingestor import FileIngestor
from app.services.ingestion.storage import StorageService
from app.services.ingestion.url_ingestor import UrlIngestor
from app.services.ingestion.version_service import VersionService

logger = logging.getLogger(__name__)

# ── Sample data definitions ────────────────────────────────────────────────

_SAMPLE_DATA: dict[str, dict] = {
    "policy": {
        "title": "示例政策文件",
        "document_type": "policy",
        "content": (
            "# 关于加强经济监测预警的通知\n\n"
            "## 第一章 总则\n\n"
            "第一条 为加强宏观经济监测预警工作，提高经济运行分析的科学性和前瞻性，"
            "制定本通知。\n\n"
            "第二条 本通知适用于各级经济监测预警机构的日常监测、专题分析和预警发布工作。\n\n"
            "## 第二章 监测体系\n\n"
            "第三条 建立覆盖主要经济指标的监测体系，包括但不限于：\n"
            "- 国内生产总值（GDP）增速\n"
            "- 居民消费价格指数（CPI）\n"
            "- 工业增加值增速\n"
            "- 固定资产投资增速\n"
            "- 进出口总额\n\n"
            "第四条 各级监测机构应当定期采集、整理、分析经济运行数据，"
            "及时发现经济运行中的趋势性、苗头性问题。\n\n"
            "## 第三章 预警机制\n\n"
            "第五条 建立经济预警指标体系，设置预警阈值。"
            "当主要经济指标偏离正常区间时，应当及时发布预警信息。\n\n"
            "第六条 预警级别分为：\n"
            "- 蓝色预警：关注级别\n"
            "- 黄色预警：警示级别\n"
            "- 橙色预警：严重级别\n"
            "- 红色预警：特别严重级别\n\n"
            "## 第四章 附则\n\n"
            "第七条 本通知自发布之日起施行。\n"
        ),
        "extension": ".md",
    },
    "annual_report": {
        "title": "示例年度报告",
        "document_type": "annual_report",
        "content": (
            "# 2024年度经济发展报告\n\n"
            "## 摘要\n\n"
            "2024年，面对复杂严峻的国际环境和国内改革发展稳定任务，"
            "国民经济持续回升向好，高质量发展扎实推进。\n\n"
            "## 一、经济运行总体情况\n\n"
            "全年国内生产总值126.06万亿元，比上年增长5.2%。"
            "分季度看，一季度同比增长4.5%，二季度增长6.3%，"
            "三季度增长4.9%，四季度增长5.2%。\n\n"
            "## 二、产业发展\n\n"
            "第一产业增加值8.98万亿元，增长4.0%；"
            "第二产业增加值48.26万亿元，增长4.7%；"
            "第三产业增加值68.82万亿元，增长5.8%。\n\n"
            "## 三、风险因素\n\n"
            "当前经济运行中存在的主要风险包括：\n"
            "- 外部环境不确定性上升\n"
            "- 部分行业产能过剩\n"
            "- 地方政府债务风险\n"
            "- 房地产市场调整压力\n\n"
            "## 四、政策建议\n\n"
            "建议继续实施积极的财政政策和稳健的货币政策，"
            "加大宏观政策调控力度，着力扩大内需，防范化解风险。\n\n"
            "## 结论\n\n"
            "总体来看，2024年经济运行呈现恢复向好态势，"
            "但面临的困难和挑战依然较多，需要保持战略定力，"
            "坚持稳中求进工作总基调。\n"
        ),
        "extension": ".md",
    },
    "academic_paper": {
        "title": "示例学术论文",
        "document_type": "academic_paper",
        "content": (
            "# 中国货币政策传导机制研究\n\n"
            "## 摘要\n\n"
            "本文基于2010-2023年季度数据，运用SVAR模型分析了中国货币政策"
            "传导机制的有效性。研究发现，数量型工具和价格型工具的传导效率"
            "存在显著差异，利率渠道的传导效果逐步增强。\n\n"
            "关键词：货币政策；传导机制；SVAR模型\n\n"
            "## 1 引言\n\n"
            "货币政策传导机制是宏观经济学的核心问题之一。"
            "理解货币政策如何影响实体经济，对于制定有效的货币政策至关重要。\n\n"
            "## 2 文献综述\n\n"
            "传统凯恩斯主义认为，货币政策通过利率渠道影响投资和消费。"
            "Mishkin（1995）系统梳理了货币政策的传导渠道，"
            "包括利率渠道、信贷渠道、资产价格渠道和汇率渠道。\n\n"
            "## 3 研究方法\n\n"
            "本文采用结构向量自回归（SVAR）模型，"
            "变量包括：M2增速、银行间同业拆借利率、CPI、工业增加值增速、"
            "固定资产投资增速。\n\n"
            "## 4 实证结果\n\n"
            "脉冲响应分析表明：\n"
            "1. 数量型工具（M2）对产出的冲击持续约6个季度\n"
            "2. 价格型工具（利率）对产出的冲击持续约4个季度\n"
            "3. 利率渠道的传导效率在2015年后显著提升\n\n"
            "## 5 结论\n\n"
            "中国货币政策传导机制正在从数量型向价格型转变，"
            "利率市场化改革显著提升了利率渠道的传导效率。"
            "建议进一步完善利率形成机制，疏通货币政策传导渠道。\n\n"
            "## 参考文献\n\n"
            "Mishkin, F.S. (1995). Symposium on the Monetary Transmission Mechanism. "
            "Journal of Economic Perspectives, 9(4), 3-10.\n"
        ),
        "extension": ".md",
    },
}


class IngestionPipeline:
    """Main entry point for document ingestion.

    Orchestrates the creation of ingestion jobs and delegates to
    :class:`FileIngestor` or :class:`UrlIngestor` depending on input type.
    """

    def __init__(self, settings: Settings, session: Session) -> None:
        self.settings = settings
        self.session = session

        # Initialize services and repositories
        self.storage = StorageService(settings)
        self.document_repo = DocumentRepository(session)
        self.ingestion_repo = IngestionRepository(session)
        self.evidence_repo = EvidenceRepository(session)
        self.deduplicator = Deduplicator(self.document_repo)
        self.version_service = VersionService(self.document_repo)

        self.file_ingestor = FileIngestor(
            storage=self.storage,
            document_repo=self.document_repo,
            ingestion_repo=self.ingestion_repo,
            evidence_repo=self.evidence_repo,
            deduplicator=self.deduplicator,
            version_service=self.version_service,
            settings=self.settings,
        )
        self.url_ingestor = UrlIngestor(
            storage=self.storage,
            document_repo=self.document_repo,
            ingestion_repo=self.ingestion_repo,
            evidence_repo=self.evidence_repo,
            deduplicator=self.deduplicator,
            version_service=self.version_service,
            settings=self.settings,
        )

    # ── File ingestion ─────────────────────────────────────────────────────

    def ingest_file(
        self,
        file_path: Path,
        original_filename: str,
        source_id: str | None = None,
        document_type: str | None = None,
        title: str | None = None,
        access_policy: str = "public",
        tags: list[str] | None = None,
    ) -> dict:
        """Create an ingestion job and run file ingestion.

        Returns a result dict with ``document_id``, ``version_id``, ``warnings``,
        or ``error`` on failure.
        """
        job = self._create_job(
            job_type="file_upload",
            source_id=source_id,
            input_type="file",
            input_reference=str(file_path),
        )
        self.session.commit()

        return self.file_ingestor.ingest_file(
            file_path=file_path,
            original_filename=original_filename,
            source_id=source_id,
            document_type=document_type,
            title=title,
            access_policy=access_policy,
            tags=tags,
            job_id=job.job_id,
            session=self.session,
        )

    # ── URL ingestion ──────────────────────────────────────────────────────

    def ingest_url(
        self,
        url: str,
        source_id: str | None = None,
        document_type: str | None = None,
        access_policy: str = "public",
        respect_robots: bool = True,
    ) -> dict:
        """Create an ingestion job and run URL ingestion.

        Returns a result dict with ``document_id``, ``version_id``, ``warnings``,
        or ``error`` on failure.
        """
        job = self._create_job(
            job_type="url_import",
            source_id=source_id,
            input_type="url",
            input_reference=url,
        )
        self.session.commit()

        return self.url_ingestor.ingest_url(
            url=url,
            source_id=source_id,
            document_type=document_type,
            access_policy=access_policy,
            respect_robots=respect_robots,
            job_id=job.job_id,
            session=self.session,
        )

    # ── Sample ingestion ───────────────────────────────────────────────────

    def ingest_sample(self, sample_type: str) -> dict:
        """Ingest sample data.

        *sample_type* can be ``'policy'``, ``'annual_report'``,
        ``'academic_paper'``, or ``'all'``.
        """
        if sample_type == "all":
            results: list[dict] = []
            for key in ("policy", "annual_report", "academic_paper"):
                result = self._ingest_single_sample(key)
                results.append(result)
            return {
                "sample_type": "all",
                "results": results,
            }

        if sample_type not in _SAMPLE_DATA:
            return {
                "error": f"Unknown sample type '{sample_type}'. "
                f"Available: {list(_SAMPLE_DATA.keys())} + 'all'",
            }

        return self._ingest_single_sample(sample_type)

    def _ingest_single_sample(self, sample_type: str) -> dict:
        """Ingest a single sample document."""
        sample = _SAMPLE_DATA[sample_type]

        # Write sample content to a temp file.
        import tempfile

        tmp_file = tempfile.NamedTemporaryFile(
            suffix=sample["extension"],
            delete=False,
            dir=str(self.storage.storage_root / "temp"),
            mode="w",
            encoding="utf-8",
        )
        try:
            tmp_file.write(sample["content"])
            tmp_file.close()
        except Exception:
            tmp_file.close()
            raise

        file_path = Path(tmp_file.name)
        filename = f"sample_{sample_type}{sample['extension']}"

        result = self.ingest_file(
            file_path=file_path,
            original_filename=filename,
            source_id=None,
            document_type=sample["document_type"],
            title=sample["title"],
            access_policy="public",
            tags=["sample"],
        )

        # Mark the document as a sample.
        if "document_id" in result:
            doc = self.document_repo.get_by_document_id(result["document_id"])
            if doc is not None:
                doc.is_sample = True
                self.session.commit()

        return result

    # ── Reprocess ──────────────────────────────────────────────────────────

    def reprocess_version(
        self,
        document_id: str,
        version_id: str | None = None,
    ) -> dict:
        """Re-parse and re-process a document version.

        If *version_id* is ``None``, the current version is used.
        """
        document = self.document_repo.get_by_document_id(document_id)
        if document is None:
            return {"error": f"Document '{document_id}' not found"}

        # Determine the version to reprocess.
        if version_id is None:
            version = self.version_service.get_current_version(document_id)
            if version is None:
                return {"error": f"No current version found for document '{document_id}'"}
            version_id = version.version_id
        else:
            versions = self.document_repo.get_versions(document_id)
            version = next((v for v in versions if v.version_id == version_id), None)
            if version is None:
                return {"error": f"Version '{version_id}' not found for document '{document_id}'"}

        # We need the original file path to re-parse.
        if not version.file_path:
            return {"error": f"Version '{version_id}' has no stored file path"}

        file_path = Path(version.file_path)
        if not file_path.is_file():
            return {"error": f"Original file not found at '{file_path}'"}

        # Create a new ingestion job for the reprocess.
        job = self._create_job(
            job_type="reprocess",
            source_id=document.source_id,
            input_type="file",
            input_reference=str(file_path),
        )
        self.session.commit()

        # Run file ingestion (this creates a new version).
        result = self.file_ingestor.ingest_file(
            file_path=file_path,
            original_filename=version.file_name or "reprocess",
            source_id=document.source_id,
            document_type=document.document_type,
            title=document.canonical_title,
            access_policy=document.access_policy,
            tags=None,
            job_id=job.job_id,
            session=self.session,
        )

        return result

    # ── Job creation ───────────────────────────────────────────────────────

    def _create_job(
        self,
        job_type: str,
        source_id: str | None = None,
        input_type: str | None = None,
        input_reference: str | None = None,
    ) -> IngestionJob:
        """Create an IngestionJob record and return it."""
        job = self.ingestion_repo.create_job(
            job_id=generate_id(JOB_PREFIX),
            job_type=job_type,
            status="pending",
            source_id=source_id,
            input_type=input_type,
            input_reference=input_reference,
            started_at=datetime.now(timezone.utc),
            progress=0.0,
        )
        return job
