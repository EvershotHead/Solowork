"use client"

import { useState } from "react"
import Link from "next/link"
import { RefreshCw, ChevronLeft, ChevronRight, Eye } from "lucide-react"
import { PageHeader } from "@/components/common/page-header"
import { StatusBadge } from "@/components/common/status-badge"
import { Loading } from "@/components/common/loading"
import { ErrorState } from "@/components/common/error-state"
import { EmptyState } from "@/components/common/empty-state"
import { useSyncRuns, useSyncRunItems } from "@/hooks/use-api"
import { formatDateTime, truncate } from "@/lib/utils"

export default function PolicySyncPage() {
  const [page, setPage] = useState(1)
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null)
  const pageSize = 20

  const { data: runs, isLoading, error, refetch } = useSyncRuns({
    page: String(page),
    page_size: String(pageSize),
  })

  const { data: runItems } = useSyncRunItems(selectedRunId!, {
    page: "1",
    page_size: "50",
  })

  const totalPages = runs?.total_pages ?? 1

  if (error) return <ErrorState title="加载失败" message={error.message} onRetry={() => refetch()} />

  return (
    <div className="space-y-6">
      <PageHeader
        title="同步历史"
        description="查看政策数据同步运行记录"
        actions={
          <div className="flex items-center gap-2">
            <button
              onClick={() => refetch()}
              className="inline-flex items-center gap-2 rounded-md border border-input px-4 py-2 text-sm font-medium hover:bg-accent transition-colors"
            >
              <RefreshCw className="h-4 w-4" />
              刷新
            </button>
            <Link
              href="/policies"
              className="inline-flex items-center gap-2 rounded-md border border-input px-4 py-2 text-sm font-medium hover:bg-accent transition-colors"
            >
              返回仪表盘
            </Link>
          </div>
        }
      />

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Run List */}
        <div className="lg:col-span-2 rounded-lg border border-border bg-card">
          <div className="border-b border-border px-6 py-4">
            <h3 className="text-sm font-medium">同步记录</h3>
          </div>
          {isLoading ? (
            <Loading text="加载同步记录..." />
          ) : !runs?.items?.length ? (
            <EmptyState title="暂无同步记录" description="配置政策来源并执行同步后将在此显示" />
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-border text-left text-muted-foreground">
                      <th className="px-4 py-3 font-medium">适配器</th>
                      <th className="px-4 py-3 font-medium">状态</th>
                      <th className="px-4 py-3 font-medium">发现</th>
                      <th className="px-4 py-3 font-medium">新建</th>
                      <th className="px-4 py-3 font-medium">更新</th>
                      <th className="px-4 py-3 font-medium">失败</th>
                      <th className="px-4 py-3 font-medium">开始时间</th>
                      <th className="px-4 py-3 font-medium">操作</th>
                    </tr>
                  </thead>
                  <tbody>
                    {runs.items.map((run) => (
                      <tr
                        key={run.sync_run_id}
                        className={`border-b border-border last:border-0 hover:bg-accent/50 transition-colors cursor-pointer ${
                          selectedRunId === run.sync_run_id ? "bg-accent/30" : ""
                        }`}
                        onClick={() => setSelectedRunId(run.sync_run_id)}
                      >
                        <td className="px-4 py-3 font-medium">{run.adapter_name}</td>
                        <td className="px-4 py-3"><StatusBadge status={run.status} /></td>
                        <td className="px-4 py-3 text-blue-600">{run.discovered_count}</td>
                        <td className="px-4 py-3 text-green-600">{run.created_count}</td>
                        <td className="px-4 py-3 text-orange-600">{run.updated_count}</td>
                        <td className="px-4 py-3 text-red-600">{run.failed_count}</td>
                        <td className="px-4 py-3 text-muted-foreground">{formatDateTime(run.started_at)}</td>
                        <td className="px-4 py-3">
                          <button
                            onClick={(e) => {
                              e.stopPropagation()
                              setSelectedRunId(run.sync_run_id)
                            }}
                            className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs text-primary hover:underline"
                          >
                            <Eye className="h-3 w-3" />
                            详情
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Pagination */}
              <div className="flex items-center justify-between border-t border-border px-4 py-3">
                <p className="text-sm text-muted-foreground">
                  共 {runs.total} 条记录，第 {runs.page}/{runs.total_pages} 页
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

        {/* Run Detail / Items */}
        <div className="rounded-lg border border-border bg-card">
          <div className="border-b border-border px-6 py-4">
            <h3 className="text-sm font-medium">同步详情</h3>
          </div>
          {!selectedRunId ? (
            <EmptyState title="请选择记录" description="点击左侧同步记录查看详情" />
          ) : !runItems?.items?.length ? (
            <EmptyState title="暂无详情" description="该同步记录暂无条目信息" />
          ) : (
            <div className="divide-y divide-border max-h-[600px] overflow-y-auto">
              {runItems.items.map((item: any, idx: number) => (
                <div key={item.item_id || idx} className="px-4 py-3 space-y-1">
                  <div className="flex items-center justify-between">
                    <p className="text-sm font-medium truncate max-w-[200px]">
                      {item.policy_title || item.document_title || `条目 ${idx + 1}`}
                    </p>
                    <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${
                      item.status === "created" ? "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300" :
                      item.status === "updated" ? "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300" :
                      item.status === "failed" ? "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300" :
                      "bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-300"
                    }`}>
                      {item.status === "created" ? "新建" :
                       item.status === "updated" ? "更新" :
                       item.status === "failed" ? "失败" :
                       item.status === "skipped" ? "跳过" : item.status}
                    </span>
                  </div>
                  {item.error_message && (
                    <p className="text-xs text-red-600 dark:text-red-400">{truncate(item.error_message, 80)}</p>
                  )}
                  {item.policy_id && (
                    <Link
                      href={`/policies/${item.policy_id}`}
                      className="text-xs text-primary hover:underline"
                    >
                      查看政策详情
                    </Link>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
