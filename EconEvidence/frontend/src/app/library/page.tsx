"use client"

import { useState, useMemo } from "react"
import Link from "next/link"
import { Search, Filter, ChevronLeft, ChevronRight } from "lucide-react"
import { PageHeader } from "@/components/common/page-header"
import { StatusBadge } from "@/components/common/status-badge"
import { AccessPolicyBadge } from "@/components/common/access-policy-badge"
import { Loading } from "@/components/common/loading"
import { ErrorState } from "@/components/common/error-state"
import { EmptyState } from "@/components/common/empty-state"
import { useDocuments, useSources } from "@/hooks/use-api"
import { formatDate, formatDateTime, getDocumentTypeLabel } from "@/lib/utils"
import type { DocumentType, DocumentStatus, AccessPolicy } from "@/types"

const documentTypes: { value: string; label: string }[] = [
  { value: "", label: "全部类型" },
  { value: "policy", label: "政策" },
  { value: "regulation", label: "法规" },
  { value: "annual_report", label: "年报" },
  { value: "company_announcement", label: "公告" },
  { value: "prospectus", label: "招股书" },
  { value: "academic_paper", label: "论文" },
  { value: "news", label: "新闻" },
  { value: "research_report", label: "研报" },
  { value: "meeting_minutes", label: "纪要" },
  { value: "webpage", label: "网页" },
  { value: "dataset", label: "数据集" },
  { value: "user_note", label: "笔记" },
  { value: "other", label: "其他" },
]

const processingStatuses: { value: string; label: string }[] = [
  { value: "", label: "全部状态" },
  { value: "pending", label: "待处理" },
  { value: "processing", label: "处理中" },
  { value: "parsed", label: "已解析" },
  { value: "failed", label: "失败" },
]

const sampleOptions: { value: string; label: string }[] = [
  { value: "", label: "全部" },
  { value: "true", label: "示例数据" },
  { value: "false", label: "非示例" },
]

export default function LibraryPage() {
  const [search, setSearch] = useState("")
  const [docType, setDocType] = useState("")
  const [sourceId, setSourceId] = useState("")
  const [status, setStatus] = useState("")
  const [isSample, setIsSample] = useState("")
  const [page, setPage] = useState(1)
  const pageSize = 20

  const params = useMemo(() => {
    const p: Record<string, string> = {
      page: String(page),
      page_size: String(pageSize),
    }
    if (search) p.search = search
    if (docType) p.document_type = docType
    if (sourceId) p.source_id = sourceId
    if (status) p.processing_status = status
    if (isSample) p.is_sample = isSample
    return p
  }, [search, docType, sourceId, status, isSample, page])

  const { data, isLoading, error, refetch } = useDocuments(params)
  const { data: sourcesData } = useSources({ page: "1", page_size: "100" })

  const totalPages = data?.total_pages ?? 1

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    setPage(1)
  }

  const handleFilterChange = () => {
    setPage(1)
  }

  if (error) return <ErrorState title="加载失败" message={error.message} onRetry={() => refetch()} />

  return (
    <div className="space-y-6">
      <PageHeader
        title="文档库"
        description="浏览和管理所有导入的文档"
        actions={
          <Link
            href="/ingest"
            className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            导入文档
          </Link>
        }
      />

      {/* Search & Filters */}
      <div className="rounded-lg border border-border bg-card p-4">
        <form onSubmit={handleSearchSubmit} className="flex flex-wrap gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <input
              type="text"
              placeholder="搜索文档标题..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full rounded-md border border-input bg-background pl-9 pr-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
          <select
            value={docType}
            onChange={(e) => { setDocType(e.target.value); handleFilterChange() }}
            className="rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          >
            {documentTypes.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
          <select
            value={sourceId}
            onChange={(e) => { setSourceId(e.target.value); handleFilterChange() }}
            className="rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          >
            <option value="">全部来源</option>
            {sourcesData?.items?.map((s) => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
          <select
            value={status}
            onChange={(e) => { setStatus(e.target.value); handleFilterChange() }}
            className="rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          >
            {processingStatuses.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
          <select
            value={isSample}
            onChange={(e) => { setIsSample(e.target.value); handleFilterChange() }}
            className="rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          >
            {sampleOptions.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
          <button
            type="submit"
            className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            <Search className="h-4 w-4" />
            搜索
          </button>
        </form>
      </div>

      {/* Document Table */}
      <div className="rounded-lg border border-border bg-card">
        {isLoading ? (
          <Loading text="加载文档列表..." />
        ) : !data?.items?.length ? (
          <EmptyState
            title="暂无文档"
            description="请先导入文档或调整筛选条件"
            action={
              <Link
                href="/ingest"
                className="inline-flex items-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
              >
                导入文档
              </Link>
            }
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-muted-foreground">
                    <th className="px-4 py-3 font-medium">标题</th>
                    <th className="px-4 py-3 font-medium">文档类型</th>
                    <th className="px-4 py-3 font-medium">来源</th>
                    <th className="px-4 py-3 font-medium">发布机构</th>
                    <th className="px-4 py-3 font-medium">发布日期</th>
                    <th className="px-4 py-3 font-medium">解析状态</th>
                    <th className="px-4 py-3 font-medium">访问策略</th>
                    <th className="px-4 py-3 font-medium">导入时间</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((doc) => (
                    <tr key={doc.id} className="border-b border-border last:border-0 hover:bg-accent/50 transition-colors">
                      <td className="px-4 py-3">
                        <Link href={`/library/${doc.id}`} className="font-medium text-primary hover:underline max-w-[300px] block truncate">
                          {doc.title}
                        </Link>
                      </td>
                      <td className="px-4 py-3">{getDocumentTypeLabel(doc.document_type)}</td>
                      <td className="px-4 py-3">{doc.source_name ?? "-"}</td>
                      <td className="px-4 py-3">-</td>
                      <td className="px-4 py-3">{formatDate(doc.published_date)}</td>
                      <td className="px-4 py-3"><StatusBadge status={doc.status} /></td>
                      <td className="px-4 py-3"><AccessPolicyBadge policy={doc.access_policy} /></td>
                      <td className="px-4 py-3">{formatDateTime(doc.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            <div className="flex items-center justify-between border-t border-border px-4 py-3">
              <p className="text-sm text-muted-foreground">
                共 {data.total} 条记录，第 {data.page}/{data.total_pages} 页
              </p>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  disabled={page <= 1}
                  className="inline-flex items-center gap-1 rounded-md border border-input px-3 py-1.5 text-sm disabled:opacity-50 disabled:cursor-not-allowed hover:bg-accent transition-colors"
                >
                  <ChevronLeft className="h-4 w-4" />
                  上一页
                </button>
                <button
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  disabled={page >= totalPages}
                  className="inline-flex items-center gap-1 rounded-md border border-input px-3 py-1.5 text-sm disabled:opacity-50 disabled:cursor-not-allowed hover:bg-accent transition-colors"
                >
                  下一页
                  <ChevronRight className="h-4 w-4" />
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  )
}
