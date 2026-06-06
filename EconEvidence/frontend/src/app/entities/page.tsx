"use client"

import { useState } from "react"
import Link from "next/link"
import {
  Search,
  X,
  ChevronDown,
  ChevronUp,
  ExternalLink,
} from "lucide-react"
import { PageHeader } from "@/components/common/page-header"
import { Loading } from "@/components/common/loading"
import { ErrorState } from "@/components/common/error-state"
import { EmptyState } from "@/components/common/empty-state"
import { useEntities, useEntityMentions } from "@/hooks/use-api"
import type { EntityType, EntityResponse } from "@/types"

const entityTypes: { value: string; label: string }[] = [
  { value: "", label: "全部类型" },
  { value: "company", label: "公司" },
  { value: "person", label: "人物" },
  { value: "location", label: "地点" },
  { value: "product", label: "产品" },
  { value: "indicator", label: "指标" },
  { value: "policy", label: "政策" },
  { value: "event", label: "事件" },
  { value: "concept", label: "概念" },
]

const entityTypeColors: Record<string, string> = {
  company: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300",
  person: "bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-300",
  location: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300",
  product: "bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-300",
  indicator: "bg-teal-100 text-teal-800 dark:bg-teal-900 dark:text-teal-300",
  policy: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300",
  event: "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300",
  concept: "bg-indigo-100 text-indigo-800 dark:bg-indigo-900 dark:text-indigo-300",
}

function getEntityTypeLabel(type: string): string {
  const labels: Record<string, string> = {
    company: "公司",
    person: "人物",
    location: "地点",
    product: "产品",
    indicator: "指标",
    policy: "政策",
    event: "事件",
    concept: "概念",
  }
  return labels[type] || type
}

export default function EntitiesPage() {
  const [typeFilter, setTypeFilter] = useState("")
  const [nameSearch, setNameSearch] = useState("")
  const [page, setPage] = useState(1)
  const [expandedEntity, setExpandedEntity] = useState<string | null>(null)

  const params: Record<string, string> = {
    page: String(page),
    page_size: "20",
  }
  if (typeFilter) params.entity_type = typeFilter
  if (nameSearch) params.search = nameSearch

  const { data, isLoading, error, refetch } = useEntities(params)

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    setPage(1)
  }

  if (error) return <ErrorState title="加载失败" message={error.message} onRetry={() => refetch()} />

  return (
    <div className="space-y-6">
      <PageHeader
        title="实体"
        description="浏览和管理文档中提取的实体信息"
      />

      {/* Filters */}
      <div className="rounded-lg border border-border bg-card p-4">
        <form onSubmit={handleSearch} className="flex flex-wrap gap-3">
          {/* Type Filter Tabs */}
          <div className="w-full">
            <div className="flex flex-wrap gap-1">
              {entityTypes.map((opt) => (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => { setTypeFilter(opt.value); setPage(1) }}
                  className={`rounded-md px-3 py-1.5 text-sm transition-colors ${
                    typeFilter === opt.value
                      ? "bg-primary text-primary-foreground"
                      : "border border-input hover:bg-accent"
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          {/* Name Search */}
          <div className="relative flex-1 min-w-[200px]">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <input
              type="text"
              value={nameSearch}
              onChange={(e) => setNameSearch(e.target.value)}
              placeholder="搜索实体名称..."
              className="w-full rounded-md border border-input bg-background pl-9 pr-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
          <button
            type="submit"
            className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            <Search className="h-4 w-4" />
            搜索
          </button>
        </form>
      </div>

      {/* Entity Table */}
      <div className="rounded-lg border border-border bg-card">
        {isLoading ? (
          <Loading text="加载实体列表..." />
        ) : !data?.items?.length ? (
          <EmptyState title="暂无实体" description="文档解析后将自动提取实体信息" />
        ) : (
          <div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-muted-foreground">
                    <th className="px-4 py-3 font-medium">名称</th>
                    <th className="px-4 py-3 font-medium">类型</th>
                    <th className="px-4 py-3 font-medium">别名</th>
                    <th className="px-4 py-3 font-medium">提及次数</th>
                    <th className="px-4 py-3 font-medium">文档数</th>
                    <th className="px-4 py-3 font-medium w-10"></th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((entity) => (
                    <EntityRow
                      key={entity.id}
                      entity={entity}
                      isExpanded={expandedEntity === entity.id}
                      onToggle={() => setExpandedEntity(expandedEntity === entity.id ? null : entity.id)}
                    />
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
                  className="rounded-md border border-input px-3 py-1.5 text-sm disabled:opacity-50 disabled:cursor-not-allowed hover:bg-accent transition-colors"
                >
                  上一页
                </button>
                <button
                  onClick={() => setPage((p) => Math.min(data.total_pages, p + 1))}
                  disabled={page >= data.total_pages}
                  className="rounded-md border border-input px-3 py-1.5 text-sm disabled:opacity-50 disabled:cursor-not-allowed hover:bg-accent transition-colors"
                >
                  下一页
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

function EntityRow({
  entity,
  isExpanded,
  onToggle,
}: {
  entity: EntityResponse
  isExpanded: boolean
  onToggle: () => void
}) {
  return (
    <>
      <tr className="border-b border-border last:border-0 hover:bg-accent/50 transition-colors">
        <td className="px-4 py-3">
          <span className="font-medium">{entity.name}</span>
          {entity.description && (
            <p className="text-xs text-muted-foreground mt-0.5 max-w-[300px] truncate">{entity.description}</p>
          )}
        </td>
        <td className="px-4 py-3">
          <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${entityTypeColors[entity.entity_type] || "bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-300"}`}>
            {getEntityTypeLabel(entity.entity_type)}
          </span>
        </td>
        <td className="px-4 py-3">
          <div className="flex flex-wrap gap-1">
            {entity.aliases && entity.aliases.length > 0 ? (
              entity.aliases.slice(0, 3).map((alias) => (
                <span key={alias} className="inline-flex items-center rounded bg-muted px-2 py-0.5 text-xs">
                  {alias}
                </span>
              ))
            ) : (
              <span className="text-xs text-muted-foreground">-</span>
            )}
            {entity.aliases && entity.aliases.length > 3 && (
              <span className="text-xs text-muted-foreground">+{entity.aliases.length - 3}</span>
            )}
          </div>
        </td>
        <td className="px-4 py-3 font-medium">{entity.mention_count}</td>
        <td className="px-4 py-3">{entity.document_count}</td>
        <td className="px-4 py-3">
          <button
            onClick={onToggle}
            className="inline-flex items-center justify-center rounded-md p-1 text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
          >
            {isExpanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </button>
        </td>
      </tr>
      {isExpanded && <EntityDetailRow entity={entity} />}
    </>
  )
}

function EntityDetailRow({ entity }: { entity: EntityResponse }) {
  const { data: mentions, isLoading } = useEntityMentions(entity.id)

  return (
    <tr>
      <td colSpan={6} className="bg-muted/30 px-8 py-4">
        <div className="space-y-4">
          {/* Entity Info */}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <p className="text-xs font-medium text-muted-foreground">标准名称</p>
              <p className="text-sm">{entity.name}</p>
            </div>
            <div>
              <p className="text-xs font-medium text-muted-foreground">类型</p>
              <p className="text-sm">{getEntityTypeLabel(entity.entity_type)}</p>
            </div>
            <div>
              <p className="text-xs font-medium text-muted-foreground">别名</p>
              <div className="flex flex-wrap gap-1 mt-0.5">
                {entity.aliases && entity.aliases.length > 0 ? (
                  entity.aliases.map((alias) => (
                    <span key={alias} className="inline-flex items-center rounded bg-muted px-2 py-0.5 text-xs">
                      {alias}
                    </span>
                  ))
                ) : (
                  <span className="text-sm text-muted-foreground">-</span>
                )}
              </div>
            </div>
            <div>
              <p className="text-xs font-medium text-muted-foreground">外部ID</p>
              <p className="text-sm text-muted-foreground">
                {entity.metadata?.external_ids
                  ? JSON.stringify(entity.metadata.external_ids)
                  : "-"}
              </p>
            </div>
          </div>

          {/* Mentions */}
          <div>
            <p className="text-xs font-medium text-muted-foreground mb-2">提及记录</p>
            {isLoading ? (
              <Loading text="加载提及记录..." />
            ) : !mentions || mentions.length === 0 ? (
              <p className="text-sm text-muted-foreground">暂无提及记录</p>
            ) : (
              <div className="space-y-2">
                {mentions.slice(0, 10).map((mention) => (
                  <div
                    key={mention.id}
                    className="flex items-start gap-3 rounded-md border border-border bg-card p-3"
                  >
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <Link
                          href={`/library/${mention.document_id}`}
                          className="text-sm font-medium text-primary hover:underline"
                        >
                          {mention.document_title}
                        </Link>
                        <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${entityTypeColors[mention.entity_type] || "bg-gray-100 text-gray-800"}`}>
                          {getEntityTypeLabel(mention.entity_type)}
                        </span>
                      </div>
                      <p className="text-sm text-muted-foreground line-clamp-2">{mention.context}</p>
                    </div>
                    <div className="flex items-center gap-2 flex-shrink-0">
                      <span className="text-xs text-muted-foreground">
                        置信度: {(mention.confidence * 100).toFixed(1)}%
                      </span>
                      <Link
                        href={`/library/${mention.document_id}`}
                        className="inline-flex items-center justify-center rounded-md p-1 text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
                      >
                        <ExternalLink className="h-3.5 w-3.5" />
                      </Link>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </td>
    </tr>
  )
}
