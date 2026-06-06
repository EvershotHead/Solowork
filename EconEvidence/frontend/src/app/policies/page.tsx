"use client"

import Link from "next/link"
import {
  Scale,
  CheckCircle,
  FileQuestion,
  XCircle,
  Clock,
  Globe,
  RefreshCw,
  Search,
  GitCompareArrows,
  Download,
} from "lucide-react"
import { PageHeader } from "@/components/common/page-header"
import { StatusBadge } from "@/components/common/status-badge"
import { Loading } from "@/components/common/loading"
import { ErrorState } from "@/components/common/error-state"
import { EmptyState } from "@/components/common/empty-state"
import { usePolicyDashboard, useSyncRuns } from "@/hooks/use-api"
import { formatDate, formatDateTime, truncate } from "@/lib/utils"

const validityLabels: Record<string, string> = {
  effective: "有效",
  expired: "已废止",
  draft: "草案",
  repealed: "已废止",
  amended: "已修订",
}

const legalLevelLabels: Record<string, string> = {
  law: "法律",
  administrative_regulation: "行政法规",
  departmental_rule: "部门规章",
  normative_document: "规范性文件",
  local_regulation: "地方性法规",
  judicial_interpretation: "司法解释",
  other: "其他",
}

export default function PolicyDashboardPage() {
  const { data: dashboard, isLoading, error, refetch } = usePolicyDashboard()
  const { data: syncRuns } = useSyncRuns({ page: "1", page_size: "5" })

  if (isLoading) return <Loading text="加载政策仪表盘..." />
  if (error) return <ErrorState title="加载失败" message={error.message} onRetry={() => refetch()} />

  const summary = dashboard?.summary ?? {}
  const recentPolicies = dashboard?.recent_policies ?? []
  const topicDistribution = dashboard?.topic_distribution ?? {}
  const toolDistribution = dashboard?.tool_distribution ?? {}
  const monthlyCounts = dashboard?.monthly_counts ?? []

  return (
    <div className="space-y-6">
      <PageHeader
        title="政策智能"
        description="政策文件采集、解析与智能分析"
        actions={
          <div className="flex items-center gap-2">
            <Link
              href="/policies/library"
              className="inline-flex items-center gap-2 rounded-md border border-input px-4 py-2 text-sm font-medium hover:bg-accent transition-colors"
            >
              <Search className="h-4 w-4" />
              政策库
            </Link>
            <Link
              href="/policies/compare"
              className="inline-flex items-center gap-2 rounded-md border border-input px-4 py-2 text-sm font-medium hover:bg-accent transition-colors"
            >
              <GitCompareArrows className="h-4 w-4" />
              政策对比
            </Link>
          </div>
        }
      />

      {/* Summary Cards */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7">
        <SummaryCard icon={<Scale className="h-5 w-5 text-blue-600 dark:text-blue-300" />} iconBg="bg-blue-100 dark:bg-blue-900" label="政策总数" value={summary.total_policies ?? 0} />
        <SummaryCard icon={<CheckCircle className="h-5 w-5 text-green-600 dark:text-green-300" />} iconBg="bg-green-100 dark:bg-green-900" label="当前有效" value={summary.effective_count ?? 0} />
        <SummaryCard icon={<FileQuestion className="h-5 w-5 text-yellow-600 dark:text-yellow-300" />} iconBg="bg-yellow-100 dark:bg-yellow-900" label="征求意见稿" value={summary.draft_count ?? 0} />
        <SummaryCard icon={<XCircle className="h-5 w-5 text-red-600 dark:text-red-300" />} iconBg="bg-red-100 dark:bg-red-900" label="已废止" value={summary.repealed_count ?? 0} />
        <SummaryCard icon={<Clock className="h-5 w-5 text-orange-600 dark:text-orange-300" />} iconBg="bg-orange-100 dark:bg-orange-900" label="待审核" value={summary.pending_review_count ?? 0} />
        <SummaryCard icon={<Globe className="h-5 w-5 text-purple-600 dark:text-purple-300" />} iconBg="bg-purple-100 dark:bg-purple-900" label="来源数" value={summary.source_count ?? 0} />
        <SummaryCard icon={<RefreshCw className="h-5 w-5 text-teal-600 dark:text-teal-300" />} iconBg="bg-teal-100 dark:bg-teal-900" label="30天同步" value={summary.sync_last_30_days ?? 0} />
      </div>

      {/* Recent Policies & Sync Runs */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Recent Policies */}
        <div className="rounded-lg border border-border bg-card">
          <div className="flex items-center justify-between border-b border-border px-6 py-4">
            <h3 className="text-sm font-medium">最近政策</h3>
            <Link href="/policies/library" className="text-xs text-primary hover:underline">查看全部</Link>
          </div>
          {!recentPolicies.length ? (
            <EmptyState title="暂无政策" description="请先配置政策来源并同步数据" />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-muted-foreground">
                    <th className="px-6 py-3 font-medium">标题</th>
                    <th className="px-6 py-3 font-medium">效力级别</th>
                    <th className="px-6 py-3 font-medium">状态</th>
                    <th className="px-6 py-3 font-medium">发布日期</th>
                  </tr>
                </thead>
                <tbody>
                  {recentPolicies.map((policy: any) => (
                    <tr key={policy.policy_id} className="border-b border-border last:border-0 hover:bg-accent/50 transition-colors">
                      <td className="px-6 py-3">
                        <Link href={`/policies/${policy.policy_id}`} className="font-medium text-primary hover:underline">
                          {truncate(policy.policy_title, 30)}
                        </Link>
                      </td>
                      <td className="px-6 py-3">{legalLevelLabels[policy.legal_level] || policy.legal_level}</td>
                      <td className="px-6 py-3">
                        <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${getValidityColor(policy.validity_status)}`}>
                          {validityLabels[policy.validity_status] || policy.validity_status}
                        </span>
                      </td>
                      <td className="px-6 py-3">{formatDate(policy.publish_date)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Recent Sync Runs */}
        <div className="rounded-lg border border-border bg-card">
          <div className="flex items-center justify-between border-b border-border px-6 py-4">
            <h3 className="text-sm font-medium">最近同步</h3>
            <Link href="/policy-sync" className="text-xs text-primary hover:underline">查看全部</Link>
          </div>
          {!syncRuns?.items?.length ? (
            <EmptyState title="暂无同步记录" description="配置政策来源后将在此显示同步进度" />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-muted-foreground">
                    <th className="px-6 py-3 font-medium">适配器</th>
                    <th className="px-6 py-3 font-medium">状态</th>
                    <th className="px-6 py-3 font-medium">发现/新建/更新</th>
                    <th className="px-6 py-3 font-medium">完成时间</th>
                  </tr>
                </thead>
                <tbody>
                  {syncRuns.items.map((run) => (
                    <tr key={run.sync_run_id} className="border-b border-border last:border-0 hover:bg-accent/50 transition-colors">
                      <td className="px-6 py-3">{run.adapter_name}</td>
                      <td className="px-6 py-3"><StatusBadge status={run.status} /></td>
                      <td className="px-6 py-3 text-xs">
                        <span className="text-blue-600">{run.discovered_count}</span>
                        {" / "}
                        <span className="text-green-600">{run.created_count}</span>
                        {" / "}
                        <span className="text-orange-600">{run.updated_count}</span>
                      </td>
                      <td className="px-6 py-3">{formatDateTime(run.completed_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* Topic & Tool Distribution */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-lg border border-border bg-card">
          <div className="border-b border-border px-6 py-4">
            <h3 className="text-sm font-medium">主题分布</h3>
          </div>
          {!Object.keys(topicDistribution).length ? (
            <EmptyState title="暂无数据" description="同步政策后将显示主题分布" />
          ) : (
            <div className="grid gap-3 p-6 sm:grid-cols-2 md:grid-cols-3">
              {Object.entries(topicDistribution).map(([topic, count]) => (
                <div key={topic} className="flex items-center gap-3 rounded-md border border-border p-3">
                  <div className="rounded-md bg-blue-100 dark:bg-blue-900 p-1.5">
                    <Scale className="h-3.5 w-3.5 text-blue-600 dark:text-blue-300" />
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground">{topic}</p>
                    <p className="text-lg font-bold">{count as number}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-lg border border-border bg-card">
          <div className="border-b border-border px-6 py-4">
            <h3 className="text-sm font-medium">工具类型分布</h3>
          </div>
          {!Object.keys(toolDistribution).length ? (
            <EmptyState title="暂无数据" description="同步政策后将显示工具类型分布" />
          ) : (
            <div className="grid gap-3 p-6 sm:grid-cols-2 md:grid-cols-3">
              {Object.entries(toolDistribution).map(([tool, count]) => (
                <div key={tool} className="flex items-center gap-3 rounded-md border border-border p-3">
                  <div className="rounded-md bg-purple-100 dark:bg-purple-900 p-1.5">
                    <Scale className="h-3.5 w-3.5 text-purple-600 dark:text-purple-300" />
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground">{tool}</p>
                    <p className="text-lg font-bold">{count as number}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Monthly Policy Counts */}
      <div className="rounded-lg border border-border bg-card">
        <div className="border-b border-border px-6 py-4">
          <h3 className="text-sm font-medium">月度政策数量</h3>
        </div>
        {!monthlyCounts.length ? (
          <EmptyState title="暂无数据" description="同步政策后将显示月度统计" />
        ) : (
          <div className="p-6">
            <div className="flex items-end gap-2 h-40">
              {monthlyCounts.map((item: any, idx: number) => {
                const maxCount = Math.max(...monthlyCounts.map((i: any) => i.count ?? 0), 1)
                const height = ((item.count ?? 0) / maxCount) * 100
                return (
                  <div key={idx} className="flex-1 flex flex-col items-center gap-1">
                    <span className="text-xs text-muted-foreground">{item.count ?? 0}</span>
                    <div
                      className="w-full bg-primary/80 rounded-t-sm transition-all hover:bg-primary"
                      style={{ height: `${Math.max(height, 4)}%` }}
                    />
                    <span className="text-xs text-muted-foreground truncate w-full text-center">{item.month ?? ""}</span>
                  </div>
                )
              })}
            </div>
          </div>
        )}
      </div>

      {/* Quick Actions */}
      <div className="rounded-lg border border-border bg-card">
        <div className="border-b border-border px-6 py-4">
          <h3 className="text-sm font-medium">快捷操作</h3>
        </div>
        <div className="grid gap-3 p-6 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-5">
          <QuickAction href="/policies/library" icon={<Search className="h-5 w-5" />} label="浏览政策库" />
          <QuickAction href="/policies/timeline" icon={<Clock className="h-5 w-5" />} label="政策时间线" />
          <QuickAction href="/policies/compare" icon={<GitCompareArrows className="h-5 w-5" />} label="政策对比" />
          <QuickAction href="/policy-sources" icon={<Globe className="h-5 w-5" />} label="配置来源" />
          <QuickAction href="/policy-sync" icon={<RefreshCw className="h-5 w-5" />} label="同步历史" />
        </div>
      </div>
    </div>
  )
}

function SummaryCard({ icon, iconBg, label, value }: { icon: React.ReactNode; iconBg: string; label: string; value: number }) {
  return (
    <div className="rounded-lg border border-border bg-card p-4">
      <div className="flex items-center gap-3">
        <div className={`${iconBg} rounded-md p-2`}>
          {icon}
        </div>
        <div>
          <p className="text-xs text-muted-foreground">{label}</p>
          <p className="text-xl font-bold">{value}</p>
        </div>
      </div>
    </div>
  )
}

function QuickAction({ href, icon, label }: { href: string; icon: React.ReactNode; label: string }) {
  return (
    <Link
      href={href}
      className="flex flex-col items-center gap-2 rounded-lg border border-border p-4 text-center transition-colors hover:bg-accent hover:text-accent-foreground"
    >
      {icon}
      <span className="text-xs font-medium">{label}</span>
    </Link>
  )
}

function getValidityColor(status: string): string {
  const colors: Record<string, string> = {
    effective: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300",
    expired: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300",
    draft: "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300",
    repealed: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300",
    amended: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300",
  }
  return colors[status] || "bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-300"
}
