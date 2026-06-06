"use client"

import Link from "next/link"
import {
  FileText,
  Globe,
  Network,
  TrendingUp,
  CheckCircle,
  Loader2,
  AlertCircle,
  Upload,
  LinkIcon,
  Library,
  Search,
  Database,
} from "lucide-react"
import { PageHeader } from "@/components/common/page-header"
import { StatusBadge } from "@/components/common/status-badge"
import { Loading } from "@/components/common/loading"
import { ErrorState } from "@/components/common/error-state"
import { EmptyState } from "@/components/common/empty-state"
import { useDashboardSummary, useDocuments, useIngestionJobs } from "@/hooks/use-api"
import { formatDate, formatDateTime, getDocumentTypeLabel, truncate } from "@/lib/utils"
import type { DocumentType } from "@/types"

const documentTypeLabels: Record<string, string> = {
  policy: "政策",
  regulation: "法规",
  annual_report: "年报",
  company_announcement: "公告",
  prospectus: "招股书",
  academic_paper: "论文",
  news: "新闻",
  research_report: "研报",
  meeting_minutes: "纪要",
  webpage: "网页",
  dataset: "数据集",
  user_note: "笔记",
  other: "其他",
}

export default function DashboardPage() {
  const { data: summary, isLoading: summaryLoading, error: summaryError, refetch: refetchSummary } = useDashboardSummary()
  const { data: recentDocs, isLoading: docsLoading } = useDocuments({ page: "1", page_size: "5" })
  const { data: recentJobs, isLoading: jobsLoading } = useIngestionJobs({ page: "1", page_size: "5" })

  if (summaryLoading) return <Loading text="加载仪表盘数据..." />
  if (summaryError) return <ErrorState title="加载失败" message={summaryError.message} onRetry={() => refetchSummary()} />

  const statusCounts = summary?.documents_by_status ?? {}
  const parsedCount = statusCounts["parsed"] ?? 0
  const processingCount = (statusCounts["processing"] ?? 0) + (statusCounts["pending"] ?? 0)
  const failedCount = statusCounts["failed"] ?? 0

  return (
    <div className="space-y-6">
      <PageHeader
        title="仪表盘"
        description="经济政策与商业证据研究平台概览"
      />

      {/* Summary Cards */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7">
        <SummaryCard icon={<FileText className="h-5 w-5 text-blue-600 dark:text-blue-300" />} iconBg="bg-blue-100 dark:bg-blue-900" label="文档总数" value={summary?.total_documents ?? 0} />
        <SummaryCard icon={<CheckCircle className="h-5 w-5 text-green-600 dark:text-green-300" />} iconBg="bg-green-100 dark:bg-green-900" label="已解析文档" value={parsedCount} />
        <SummaryCard icon={<Loader2 className="h-5 w-5 text-yellow-600 dark:text-yellow-300" />} iconBg="bg-yellow-100 dark:bg-yellow-900" label="处理中任务" value={processingCount} />
        <SummaryCard icon={<AlertCircle className="h-5 w-5 text-red-600 dark:text-red-300" />} iconBg="bg-red-100 dark:bg-red-900" label="失败任务" value={failedCount} />
        <SummaryCard icon={<Globe className="h-5 w-5 text-purple-600 dark:text-purple-300" />} iconBg="bg-purple-100 dark:bg-purple-900" label="来源数量" value={summary?.total_sources ?? 0} />
        <SummaryCard icon={<TrendingUp className="h-5 w-5 text-orange-600 dark:text-orange-300" />} iconBg="bg-orange-100 dark:bg-orange-900" label="证据片段数量" value={summary?.total_evidence ?? 0} />
        <SummaryCard icon={<Network className="h-5 w-5 text-teal-600 dark:text-teal-300" />} iconBg="bg-teal-100 dark:bg-teal-900" label="实体数量" value={summary?.total_entities ?? 0} />
      </div>

      {/* Recent Documents & Jobs */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Recent Documents */}
        <div className="rounded-lg border border-border bg-card">
          <div className="flex items-center justify-between border-b border-border px-6 py-4">
            <h3 className="text-sm font-medium">最近文档</h3>
            <Link href="/library" className="text-xs text-primary hover:underline">查看全部</Link>
          </div>
          {docsLoading ? (
            <Loading text="加载中..." />
          ) : !recentDocs?.items?.length ? (
            <EmptyState title="暂无文档" description="请先添加数据源或导入文档" />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-muted-foreground">
                    <th className="px-6 py-3 font-medium">标题</th>
                    <th className="px-6 py-3 font-medium">类型</th>
                    <th className="px-6 py-3 font-medium">来源</th>
                    <th className="px-6 py-3 font-medium">状态</th>
                    <th className="px-6 py-3 font-medium">发布日期</th>
                  </tr>
                </thead>
                <tbody>
                  {recentDocs.items.map((doc) => (
                    <tr key={doc.id} className="border-b border-border last:border-0 hover:bg-accent/50 transition-colors">
                      <td className="px-6 py-3">
                        <Link href={`/library/${doc.id}`} className="font-medium text-primary hover:underline">
                          {truncate(doc.title, 30)}
                        </Link>
                      </td>
                      <td className="px-6 py-3">{getDocumentTypeLabel(doc.document_type)}</td>
                      <td className="px-6 py-3">{doc.source_name ?? "-"}</td>
                      <td className="px-6 py-3"><StatusBadge status={doc.status} /></td>
                      <td className="px-6 py-3">{formatDate(doc.published_date)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Recent Ingestion Jobs */}
        <div className="rounded-lg border border-border bg-card">
          <div className="flex items-center justify-between border-b border-border px-6 py-4">
            <h3 className="text-sm font-medium">处理任务</h3>
            <Link href="/ingest" className="text-xs text-primary hover:underline">查看全部</Link>
          </div>
          {jobsLoading ? (
            <Loading text="加载中..." />
          ) : !recentJobs?.items?.length ? (
            <EmptyState title="暂无处理任务" description="导入文档后将在此显示处理进度" />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-muted-foreground">
                    <th className="px-6 py-3 font-medium">任务ID</th>
                    <th className="px-6 py-3 font-medium">类型</th>
                    <th className="px-6 py-3 font-medium">状态</th>
                    <th className="px-6 py-3 font-medium">创建时间</th>
                    <th className="px-6 py-3 font-medium">错误</th>
                  </tr>
                </thead>
                <tbody>
                  {recentJobs.items.map((job) => (
                    <tr key={job.id} className="border-b border-border last:border-0 hover:bg-accent/50 transition-colors">
                      <td className="px-6 py-3 font-mono text-xs">{truncate(job.id, 8)}</td>
                      <td className="px-6 py-3">{job.job_type}</td>
                      <td className="px-6 py-3"><StatusBadge status={job.status} /></td>
                      <td className="px-6 py-3">{formatDateTime(job.created_at)}</td>
                      <td className="px-6 py-3 text-xs text-destructive">{job.error_message ? truncate(job.error_message, 30) : "-"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* Document Type Distribution */}
      <div className="rounded-lg border border-border bg-card">
        <div className="border-b border-border px-6 py-4">
          <h3 className="text-sm font-medium">文档类型分布</h3>
        </div>
        {!summary?.documents_by_type || Object.keys(summary.documents_by_type).length === 0 ? (
          <EmptyState title="暂无数据" description="导入文档后将显示类型分布" />
        ) : (
          <div className="grid gap-3 p-6 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6">
            {Object.entries(summary.documents_by_type).map(([type, count]) => (
              <div key={type} className="flex items-center gap-3 rounded-md border border-border p-3">
                <FileText className="h-4 w-4 text-muted-foreground" />
                <div>
                  <p className="text-xs text-muted-foreground">{documentTypeLabels[type] || type}</p>
                  <p className="text-lg font-bold">{count}</p>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Quick Actions */}
      <div className="rounded-lg border border-border bg-card">
        <div className="border-b border-border px-6 py-4">
          <h3 className="text-sm font-medium">快捷操作</h3>
        </div>
        <div className="grid gap-3 p-6 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-6">
          <QuickAction href="/ingest" icon={<Upload className="h-5 w-5" />} label="上传文件" />
          <QuickAction href="/ingest" icon={<LinkIcon className="h-5 w-5" />} label="导入URL" />
          <QuickAction href="/library" icon={<Library className="h-5 w-5" />} label="打开文档库" />
          <QuickAction href="/search" icon={<Search className="h-5 w-5" />} label="搜索证据" />
          <QuickAction href="/sources" icon={<Globe className="h-5 w-5" />} label="查看来源" />
          <QuickAction href="/ingest" icon={<Database className="h-5 w-5" />} label="加载Sample数据" />
        </div>
      </div>
    </div>
  )
}

function SummaryCard({ icon, iconBg, label, value }: { icon: React.ReactNode; iconBg: string; label: string; value: number }) {
  return (
    <div className="rounded-lg border border-border bg-card p-4">
      <div className="flex items-center gap-3">
        <div className={cn_icon(iconBg, "rounded-md p-2")}>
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

function cn_icon(...classes: string[]) {
  return classes.filter(Boolean).join(" ")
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
