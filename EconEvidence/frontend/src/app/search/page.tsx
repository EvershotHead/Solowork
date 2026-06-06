"use client"

import { useState, useMemo } from "react"
import Link from "next/link"
import {
  Search,
  Filter,
  Copy,
  ExternalLink,
  CheckCircle,
} from "lucide-react"
import { PageHeader } from "@/components/common/page-header"
import { AccessPolicyBadge } from "@/components/common/access-policy-badge"
import { Loading } from "@/components/common/loading"
import { EmptyState } from "@/components/common/empty-state"
import { useSearch, useSources } from "@/hooks/use-api"
import { formatDate, getDocumentTypeLabel, truncate } from "@/lib/utils"
import type { SearchMode, DocumentType } from "@/types"

const searchModes: { value: SearchMode; label: string; description: string }[] = [
  { value: "keyword", label: "关键词", description: "精确关键词匹配" },
  { value: "semantic", label: "语义", description: "基于语义理解搜索" },
  { value: "hybrid", label: "混合", description: "结合关键词和语义" },
]

const documentTypeOptions: { value: DocumentType; label: string }[] = [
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
  { value: "other", label: "其他" },
]

export default function SearchPage() {
  const [query, setQuery] = useState("")
  const [mode, setMode] = useState<SearchMode>("hybrid")
  const [selectedDocTypes, setSelectedDocTypes] = useState<DocumentType[]>([])
  const [selectedSourceIds, setSelectedSourceIds] = useState<string[]>([])
  const [dateFrom, setDateFrom] = useState("")
  const [dateTo, setDateTo] = useState("")
  const [submittedQuery, setSubmittedQuery] = useState<string | null>(null)
  const [showFilters, setShowFilters] = useState(false)
  const [copiedId, setCopiedId] = useState<string | null>(null)

  const { data: sourcesData } = useSources({ page: "1", page_size: "100" })

  const searchRequest = useMemo(() => {
    if (!submittedQuery) return null
    return {
      query: submittedQuery,
      mode,
      document_types: selectedDocTypes.length > 0 ? selectedDocTypes : undefined,
      source_ids: selectedSourceIds.length > 0 ? selectedSourceIds : undefined,
      date_from: dateFrom || undefined,
      date_to: dateTo || undefined,
      page: 1,
      page_size: 20,
    }
  }, [submittedQuery, mode, selectedDocTypes, selectedSourceIds, dateFrom, dateTo])

  const { data: searchResult, isLoading, error } = useSearch(searchRequest)

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    if (query.trim()) {
      setSubmittedQuery(query.trim())
    }
  }

  const toggleDocType = (type: DocumentType) => {
    setSelectedDocTypes((prev) =>
      prev.includes(type) ? prev.filter((t) => t !== type) : [...prev, type]
    )
  }

  const toggleSourceId = (id: string) => {
    setSelectedSourceIds((prev) =>
      prev.includes(id) ? prev.filter((s) => s !== id) : [...prev, id]
    )
  }

  const copyCitation = (item: any) => {
    const citation = `${item.title}. ${item.source_name ?? "未知来源"}. ${formatDate(item.published_date)}. [${getDocumentTypeLabel(item.document_type)}]`
    navigator.clipboard.writeText(citation)
    setCopiedId(item.document_id)
    setTimeout(() => setCopiedId(null), 2000)
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="搜索"
        description="搜索文档和证据片段"
      />

      {/* Search Bar */}
      <div className="rounded-lg border border-border bg-card p-4">
        <form onSubmit={handleSearch} className="space-y-4">
          <div className="flex gap-3">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="输入搜索内容..."
                className="w-full rounded-md border border-input bg-background pl-9 pr-3 py-2.5 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
              />
            </div>
            <button
              type="submit"
              className="inline-flex items-center gap-2 rounded-md bg-primary px-6 py-2.5 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
            >
              <Search className="h-4 w-4" />
              搜索
            </button>
            <button
              type="button"
              onClick={() => setShowFilters(!showFilters)}
              className={`inline-flex items-center gap-2 rounded-md border px-4 py-2.5 text-sm font-medium transition-colors hover:bg-accent ${
                showFilters ? "border-primary text-primary" : "border-input"
              }`}
            >
              <Filter className="h-4 w-4" />
              筛选
            </button>
          </div>

          {/* Mode Selector */}
          <div className="flex items-center gap-2">
            <span className="text-sm text-muted-foreground">搜索模式:</span>
            <div className="flex rounded-md border border-input overflow-hidden">
              {searchModes.map((m) => (
                <button
                  key={m.value}
                  type="button"
                  onClick={() => setMode(m.value)}
                  className={`px-4 py-1.5 text-sm transition-colors ${
                    mode === m.value
                      ? "bg-primary text-primary-foreground"
                      : "hover:bg-accent"
                  }`}
                  title={m.description}
                >
                  {m.label}
                </button>
              ))}
            </div>
          </div>

          {/* Filters */}
          {showFilters && (
            <div className="border-t border-border pt-4 space-y-4">
              {/* Document Types */}
              <div className="space-y-2">
                <p className="text-sm font-medium">文档类型</p>
                <div className="flex flex-wrap gap-2">
                  {documentTypeOptions.map((opt) => (
                    <label
                      key={opt.value}
                      className={`inline-flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-sm cursor-pointer transition-colors ${
                        selectedDocTypes.includes(opt.value)
                          ? "border-primary bg-primary/10 text-primary"
                          : "border-input hover:bg-accent"
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={selectedDocTypes.includes(opt.value)}
                        onChange={() => toggleDocType(opt.value)}
                        className="sr-only"
                      />
                      {opt.label}
                    </label>
                  ))}
                </div>
              </div>

              {/* Sources */}
              {sourcesData?.items && sourcesData.items.length > 0 && (
                <div className="space-y-2">
                  <p className="text-sm font-medium">数据来源</p>
                  <div className="flex flex-wrap gap-2">
                    {sourcesData.items.map((source) => (
                      <label
                        key={source.id}
                        className={`inline-flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-sm cursor-pointer transition-colors ${
                          selectedSourceIds.includes(source.id)
                            ? "border-primary bg-primary/10 text-primary"
                            : "border-input hover:bg-accent"
                        }`}
                      >
                        <input
                          type="checkbox"
                          checked={selectedSourceIds.includes(source.id)}
                          onChange={() => toggleSourceId(source.id)}
                          className="sr-only"
                        />
                        {source.name}
                      </label>
                    ))}
                  </div>
                </div>
              )}

              {/* Date Range */}
              <div className="flex items-end gap-4">
                <div className="space-y-2">
                  <label className="text-sm font-medium">起始日期</label>
                  <input
                    type="date"
                    value={dateFrom}
                    onChange={(e) => setDateFrom(e.target.value)}
                    className="rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">截止日期</label>
                  <input
                    type="date"
                    value={dateTo}
                    onChange={(e) => setDateTo(e.target.value)}
                    className="rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                  />
                </div>
              </div>
            </div>
          )}
        </form>
      </div>

      {/* Results */}
      {!submittedQuery ? (
        <div className="rounded-lg border border-border bg-card">
          <EmptyState
            title="输入关键词开始搜索"
            description="支持关键词、语义和混合搜索模式"
          />
        </div>
      ) : isLoading ? (
        <Loading text="搜索中..." />
      ) : error ? (
        <div className="rounded-lg border border-border bg-card">
          <EmptyState title="搜索失败" description={error.message} />
        </div>
      ) : !searchResult?.results?.length ? (
        <div className="rounded-lg border border-border bg-card">
          <EmptyState title="未找到相关结果" description="请尝试调整搜索关键词或筛选条件" />
        </div>
      ) : (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <p className="text-sm text-muted-foreground">
              找到 {searchResult.total} 条结果（{searchModes.find((m) => m.value === searchResult.mode)?.label}模式）
            </p>
          </div>

          {searchResult.results.map((item, idx) => (
            <div
              key={`${item.document_id}-${idx}`}
              className="rounded-lg border border-border bg-card p-4 hover:border-primary/50 transition-colors"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <Link
                      href={`/library/${item.document_id}`}
                      className="text-base font-medium text-primary hover:underline truncate"
                    >
                      {item.title}
                    </Link>
                    <AccessPolicyBadge policy={item.access_policy} />
                  </div>
                  <div className="flex items-center gap-3 text-xs text-muted-foreground mb-2">
                    <span>{getDocumentTypeLabel(item.document_type)}</span>
                    <span>{item.source_name ?? "未知来源"}</span>
                    <span>{formatDate(item.published_date)}</span>
                    {item.score > 0 && (
                      <span className="text-primary font-medium">
                        相关度: {(item.score * 100).toFixed(1)}%
                      </span>
                    )}
                  </div>
                  <p className="text-sm text-muted-foreground line-clamp-3">
                    {item.content}
                  </p>
                  {item.highlights && item.highlights.length > 0 && (
                    <div className="mt-2 space-y-1">
                      {item.highlights.slice(0, 2).map((highlight, hIdx) => (
                        <p
                          key={hIdx}
                          className="text-sm bg-yellow-50 dark:bg-yellow-950 px-2 py-1 rounded"
                          dangerouslySetInnerHTML={{ __html: highlight }}
                        />
                      ))}
                    </div>
                  )}
                </div>
                <div className="flex items-center gap-1 flex-shrink-0">
                  <button
                    onClick={() => copyCitation(item)}
                    className="inline-flex items-center justify-center rounded-md p-2 text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
                    title="复制引用"
                  >
                    {copiedId === item.document_id ? (
                      <CheckCircle className="h-4 w-4 text-green-600" />
                    ) : (
                      <Copy className="h-4 w-4" />
                    )}
                  </button>
                  <Link
                    href={`/library/${item.document_id}`}
                    className="inline-flex items-center justify-center rounded-md p-2 text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
                    title="查看文档"
                  >
                    <ExternalLink className="h-4 w-4" />
                  </Link>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
