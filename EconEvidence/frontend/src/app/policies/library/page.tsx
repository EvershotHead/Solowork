"use client"

import { useState, useMemo } from "react"
import Link from "next/link"
import { Search, Filter, ChevronLeft, ChevronRight } from "lucide-react"
import { PageHeader } from "@/components/common/page-header"
import { Loading } from "@/components/common/loading"
import { ErrorState } from "@/components/common/error-state"
import { EmptyState } from "@/components/common/empty-state"
import { usePolicies } from "@/hooks/use-api"
import { formatDate, formatDateTime, truncate } from "@/lib/utils"

const legalLevelOptions: { value: string; label: string }[] = [
  { value: "", label: "全部效力级别" },
  { value: "law", label: "法律" },
  { value: "administrative_regulation", label: "行政法规" },
  { value: "departmental_rule", label: "部门规章" },
  { value: "normative_document", label: "规范性文件" },
  { value: "local_regulation", label: "地方性法规" },
  { value: "judicial_interpretation", label: "司法解释" },
  { value: "other", label: "其他" },
]

const validityOptions: { value: string; label: string }[] = [
  { value: "", label: "全部状态" },
  { value: "effective", label: "有效" },
  { value: "expired", label: "已废止" },
  { value: "draft", label: "草案" },
  { value: "repealed", label: "已废止" },
  { value: "amended", label: "已修订" },
]

const orientationOptions: { value: string; label: string }[] = [
  { value: "", label: "全部取向" },
  { value: "encouraging", label: "鼓励性" },
  { value: "restrictive", label: "限制性" },
  { value: "neutral", label: "中性" },
  { value: "mandatory", label: "强制性" },
]

const legalLevelLabels: Record<string, string> = {
  law: "法律",
  administrative_regulation: "行政法规",
  departmental_rule: "部门规章",
  normative_document: "规范性文件",
  local_regulation: "地方性法规",
  judicial_interpretation: "司法解释",
  other: "其他",
}

export default function PolicyLibraryPage() {
  const [search, setSearch] = useState("")
  const [legalLevel, setLegalLevel] = useState("")
  const [validity, setValidity] = useState("")
  const [orientation, setOrientation] = useState("")
  const [page, setPage] = useState(1)
  const pageSize = 20

  const params = useMemo(() => {
    const p: Record<string, string> = {
      page: String(page),
      page_size: String(pageSize),
    }
    if (search) p.search = search
    if (legalLevel) p.legal_level = legalLevel
    if (validity) p.validity_status = validity
    if (orientation) p.policy_orientation = orientation
    return p
  }, [search, legalLevel, validity, orientation, page])

  const { data, isLoading, error, refetch } = usePolicies(params)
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
        title="政策库"
        description="浏览和检索所有政策文件"
        actions={
          <Link
            href="/policies"
            className="inline-flex items-center gap-2 rounded-md border border-input px-4 py-2 text-sm font-medium hover:bg-accent transition-colors"
          >
            返回仪表盘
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
              placeholder="搜索政策标题或文号..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full rounded-md border border-input bg-background pl-9 pr-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
          <select
            value={legalLevel}
            onChange={(e) => { setLegalLevel(e.target.value); handleFilterChange() }}
            className="rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          >
            {legalLevelOptions.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
          <select
            value={validity}
            onChange={(e) => { setValidity(e.target.value); handleFilterChange() }}
            className="rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          >
            {validityOptions.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
          <select
            value={orientation}
            onChange={(e) => { setOrientation(e.target.value); handleFilterChange() }}
            className="rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          >
            {orientationOptions.map((opt) => (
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

      {/* Policy Table */}
      <div className="rounded-lg border border-border bg-card">
        {isLoading ? (
          <Loading text="加载政策列表..." />
        ) : !data?.items?.length ? (
          <EmptyState
            title="暂无政策"
            description="请先配置政策来源并同步数据"
            action={
              <Link
                href="/policy-sources"
                className="inline-flex items-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
              >
                配置来源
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
                    <th className="px-4 py-3 font-medium">文号</th>
                    <th className="px-4 py-3 font-medium">效力级别</th>
                    <th className="px-4 py-3 font-medium">有效性</th>
                    <th className="px-4 py-3 font-medium">政策取向</th>
                    <th className="px-4 py-3 font-medium">发布日期</th>
                    <th className="px-4 py-3 font-medium">审核状态</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((policy) => (
                    <tr key={policy.policy_id} className="border-b border-border last:border-0 hover:bg-accent/50 transition-colors">
                      <td className="px-4 py-3">
                        <Link href={`/policies/${policy.policy_id}`} className="font-medium text-primary hover:underline max-w-[300px] block truncate">
                          {policy.policy_title}
                        </Link>
                      </td>
                      <td className="px-4 py-3 text-muted-foreground">{policy.document_number || "-"}</td>
                      <td className="px-4 py-3">{legalLevelLabels[policy.legal_level] || policy.legal_level}</td>
                      <td className="px-4 py-3">
                        <ValidityBadge status={policy.validity_status} />
                      </td>
                      <td className="px-4 py-3">{policy.policy_orientation || "-"}</td>
                      <td className="px-4 py-3">{formatDate(policy.publish_date)}</td>
                      <td className="px-4 py-3">
                        <ReviewStatusBadge status={policy.manual_review_status} />
                      </td>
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

function ValidityBadge({ status }: { status: string }) {
  const labels: Record<string, string> = {
    effective: "有效", expired: "已废止", draft: "草案",
    repealed: "已废止", amended: "已修订",
  }
  const colors: Record<string, string> = {
    effective: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300",
    expired: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300",
    draft: "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300",
    repealed: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300",
    amended: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300",
  }
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${colors[status] || "bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-300"}`}>
      {labels[status] || status}
    </span>
  )
}

function ReviewStatusBadge({ status }: { status: string }) {
  const labels: Record<string, string> = {
    pending: "待审核", approved: "已通过", rejected: "已驳回", in_review: "审核中",
  }
  const colors: Record<string, string> = {
    pending: "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300",
    approved: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300",
    rejected: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300",
    in_review: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300",
  }
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${colors[status] || "bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-300"}`}>
      {labels[status] || status}
    </span>
  )
}
