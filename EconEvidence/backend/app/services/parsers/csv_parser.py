from __future__ import annotations

import io
from pathlib import Path

import pandas as pd

from .base import BaseDocumentParser, ParsedDocument, ParsedSection, ParsedTable

_MAX_PREVIEW_ROWS = 100
_MAX_SAMPLING_ROWS = 1000


class CSVParser(BaseDocumentParser):
    parser_name: str = "csv"
    parser_version: str = "1.0.0"
    supported_mime_types: list[str] = [
        "text/csv",
        "application/csv",
        "text/tab-separated-values",
    ]
    supported_extensions: list[str] = [".csv", ".tsv"]

    def parse(self, file_path: Path, metadata: dict | None = None) -> ParsedDocument:
        metadata = metadata or {}
        warnings: list[str] = []

        try:
            # --- 读取CSV ---
            df = self._read_csv(file_path, warnings)
            if df is None:
                return ParsedDocument(
                    warnings=warnings,
                    metadata=metadata,
                )

            row_count = len(df)
            col_count = len(df.columns)

            # --- 列名摘要 ---
            columns = list(df.columns)

            # --- 数据类型检测 ---
            column_types = self._detect_column_types(df)

            # --- 缺失值统计 ---
            missing_values = self._detect_missing_values(df)

            # --- 生成文本预览 ---
            preview_df = df.head(_MAX_PREVIEW_ROWS)
            preview_text = preview_df.to_string(index=False)

            # --- 生成schema描述 ---
            col_descriptions = [
                f"{col} ({column_types.get(col, 'unknown')})"
                for col in columns
            ]
            schema_description = (
                f"CSV dataset with {row_count} rows and {col_count} columns: "
                + ", ".join(col_descriptions)
            )

            # --- 缺失值信息 ---
            missing_parts: list[str] = []
            for col, count in missing_values.items():
                if count > 0:
                    pct = round(count / row_count * 100, 1) if row_count > 0 else 0
                    missing_parts.append(f"{col}: {count} ({pct}%)")
            missing_summary = "; ".join(missing_parts) if missing_parts else "无缺失值"

            # --- 构建ParsedTable ---
            table = self._build_table(df, columns, column_types)

            # --- 构建章节 ---
            sections = self._build_sections(
                schema_description, missing_summary, column_types, row_count, col_count
            )

            # --- 统计 ---
            metadata.update(
                {
                    "row_count": row_count,
                    "column_count": col_count,
                    "column_types": column_types,
                    "missing_values": missing_values,
                    "preview_row_limit": _MAX_PREVIEW_ROWS,
                }
            )

            return ParsedDocument(
                title=file_path.stem,
                language="en",
                text=schema_description,
                sections=sections,
                pages=[],
                tables=[table],
                metadata=metadata,
                warnings=warnings,
            )
        except Exception as exc:
            warnings.append(f"CSV解析过程中出错: {exc}")
            return ParsedDocument(
                metadata=metadata,
                warnings=warnings,
            )

    # ------------------------------------------------------------------
    # 内部辅助方法
    # ------------------------------------------------------------------

    @staticmethod
    def _read_csv(file_path: Path, warnings: list[str]) -> pd.DataFrame | None:
        """读取CSV文件，自动检测分隔符和编码。"""
        if not file_path.exists():
            warnings.append(f"文件不存在: {file_path}")
            return None

        suffix = file_path.suffix.lower()
        is_tsv = suffix == ".tsv"

        for encoding in ("utf-8", "utf-8-sig", "latin-1", "gbk"):
            try:
                kwargs: dict = {
                    "encoding": encoding,
                    "nrows": _MAX_SAMPLING_ROWS,
                }
                if is_tsv:
                    kwargs["sep"] = "\t"
                else:
                    kwargs["sep"] = ","
                df = pd.read_csv(file_path, **kwargs)
                if encoding not in ("utf-8", "utf-8-sig"):
                    warnings.append(f"CSV文件使用{encoding}编码读取")
                return df
            except UnicodeDecodeError:
                continue
            except pd.errors.ParserError as exc:
                warnings.append(f"CSV解析器错误: {exc}")
                # 尝试更宽松的解析
                try:
                    df = pd.read_csv(
                        file_path,
                        sep="\t" if is_tsv else ",",
                        encoding=encoding,
                        nrows=_MAX_SAMPLING_ROWS,
                        on_bad_lines="skip",
                    )
                    warnings.append("部分行因格式问题被跳过")
                    return df
                except Exception:
                    continue
            except Exception as exc:
                warnings.append(f"读取CSV文件失败: {exc}")
                continue

        warnings.append("无法以任何支持的编码读取CSV文件")
        return None

    @staticmethod
    def _detect_column_types(df: pd.DataFrame) -> dict[str, str]:
        """检测每列的数据类型。"""
        column_types: dict[str, str] = {}
        for col in df.columns:
            dtype = df[col].dtype
            if pd.api.types.is_integer_dtype(dtype):
                column_types[col] = "integer"
            elif pd.api.types.is_float_dtype(dtype):
                column_types[col] = "float"
            elif pd.api.types.is_numeric_dtype(dtype):
                column_types[col] = "numeric"
            elif pd.api.types.is_datetime64_any_dtype(dtype):
                column_types[col] = "datetime"
            elif pd.api.types.is_bool_dtype(dtype):
                column_types[col] = "boolean"
            else:
                # 尝试推断是否为日期列
                sample = df[col].dropna().head(20)
                if len(sample) > 0:
                    try:
                        pd.to_datetime(sample, infer_datetime_format=True)
                        column_types[col] = "date"
                        continue
                    except (ValueError, TypeError):
                        pass
                column_types[col] = "string"
        return column_types

    @staticmethod
    def _detect_missing_values(df: pd.DataFrame) -> dict[str, int]:
        """统计每列的缺失值数量。"""
        return {col: int(df[col].isna().sum()) for col in df.columns}

    @staticmethod
    def _build_table(
        df: pd.DataFrame,
        columns: list[str],
        column_types: dict[str, str],
    ) -> ParsedTable:
        """构建ParsedTable对象。"""
        preview_df = df.head(_MAX_PREVIEW_ROWS)
        headers = columns
        rows: list[list[str]] = []
        for _, row in preview_df.iterrows():
            row_data = [str(row[col]) if pd.notna(row[col]) else "" for col in columns]
            rows.append(row_data)

        # 生成文本表示
        type_line = " | ".join(
            column_types.get(col, "string") for col in columns
        )
        header_line = " | ".join(columns)
        separator = "-|-".join("---" for _ in columns)
        data_lines = [" | ".join(row) for row in rows]
        text_representation = "\n".join(
            [header_line, type_line, separator, *data_lines]
        )

        return ParsedTable(
            caption=None,
            headers=headers,
            rows=rows,
            text_representation=text_representation,
        )

    @staticmethod
    def _build_sections(
        schema_description: str,
        missing_summary: str,
        column_types: dict[str, int | str],
        row_count: int,
        col_count: int,
    ) -> list[ParsedSection]:
        """构建章节信息。"""
        sections: list[ParsedSection] = []

        # Schema描述
        sections.append(
            ParsedSection(
                title="Schema",
                section_type="heading",
                level=1,
                order_index=0,
                text_content=schema_description,
            )
        )

        # 列类型详情
        type_details = "\n".join(
            f"  - {col}: {dtype}" for col, dtype in column_types.items()
        )
        sections.append(
            ParsedSection(
                title="Column Types",
                section_type="heading",
                level=2,
                order_index=1,
                text_content=type_details,
            )
        )

        # 缺失值
        sections.append(
            ParsedSection(
                title="Missing Values",
                section_type="heading",
                level=2,
                order_index=2,
                text_content=missing_summary,
            )
        )

        # 统计摘要
        sections.append(
            ParsedSection(
                title="Summary",
                section_type="heading",
                level=2,
                order_index=3,
                text_content=f"Rows: {row_count}, Columns: {col_count}",
            )
        )

        return sections
