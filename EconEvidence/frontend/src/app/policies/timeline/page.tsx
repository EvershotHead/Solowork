"use client"

import { useState } from "react"
import Link from "next/link"
import { Calendar, Filter, ArrowRight } from "lucide-react"
import { PageHeader } from "@/components/common/page-header"
import { Loading } from "@/components/common/loading"
import { ErrorState } from "@/components/common/error-state"
import { EmptyState } from "@/components/common/empty-state"
import { usePolicyTimeline } from "@/hooks/use-api"
import { formatDate } from "@/lib/utils"
import type { PolicyTimelineEvent } from "@/types"

const eventTypeOptions: { value: string; label: string }[] = [
  { value: "", label: "全部类型" },
  { value: "published", label: "发布" },
  { value: "effective", label: "生效" },
  { value: "expired", label: "失效" },
  { value: "amended", label: "修订" },
  { value: "repealed", label: "废止" },
]

const eventTypeLabels: Record<string, string> = {
  published: "发布",
  effective: "生效",
  expired: "失效",
  amended: "修订",
  repealed: "废止",
}

const eventTypeColors: Record<string, string> = {
  published: "bg-blue-500",
  effective: "bg-green-500",
  expired: "bg-red-500",
  amended: "bg-purple-500",
  repealed: "bg-orange-500",
}

export default function PolicyTimelinePage() {
  const [dateFrom, setDateFrom] = useState("")
  const [dateTo, setDateTo] = useState("")
  const [eventType, setEventType] = useState("")

  const params: Record<string, string> = {}
  if (dateFrom) params.date_from = dateFrom
  if (dateTo) params.date_to = dateTo
  if (eventType) params.event_type = eventType

  const { data: events, isLoading, error, refetch } = usePolicyTimeline(Object.keys(params).length > 0 ? params : undefined)

  if (error) return <ErrorState title="加载失败" message={error.message} onRetry={() => refetch()} />

  return (
    <div className="space-y-6">
      <PageHeader
        title="政策时间线"
        description="按时间顺序浏览政策事件"
        actions={
          <Link
            href="/policies"
            className="inline-flex items-center gap-2 rounded-md border border-input px-4 py-2 text-sm font-medium hover:bg-accent transition-colors"
          >
            返回仪表盘
          </Link>
        }
      />

      {/* Filters */}
      <div className="rounded-lg border border-border bg-card p-4">
        <div className="flex flex-wrap items-end gap-3">
          <div className="space-y-1">
            <label className="text-xs font-medium text-muted-foreground">开始日期</label>
            <input
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              className="rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-medium text-muted-foreground">结束日期</label>
            <input
              type="date"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              className="rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-medium text-muted-foreground">事件类型</label>
            <select
              value={eventType}
              onChange={(e) => setEventType(e.target.value)}
              className="rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            >
              {eventTypeOptions.map((opt) => (
                <option key={opt.value} value={opt.value}>{opt.label}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Timeline */}
      <div className="rounded-lg border border-border bg-card">
        {isLoading ? (
          <Loading text="加载时间线..." />
        ) : !events?.length ? (
          <EmptyState title="暂无事件" description="调整筛选条件或等待政策数据同步" />
        ) : (
          <div className="p-6">
            <div className="relative space-y-0">
              {events.map((event: PolicyTimelineEvent, idx: number) => (
                <div key={event.event_id} className="flex items-start gap-4 pb-8 last:pb-0">
                  {/* Timeline line and dot */}
                  <div className="flex flex-col items-center flex-shrink-0">
                    <div className={`rounded-full p-1 ${eventTypeColors[event.event_type] || "bg-gray-500"}`}>
                      <div className="h-2 w-2 rounded-full bg-white" />
                    </div>
                    {idx < events.length - 1 && <div className="w-px flex-1 bg-border mt-1" />}
                  </div>

                  {/* Event content */}
                  <div className="flex-1 space-y-2 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium text-white ${eventTypeColors[event.event_type] || "bg-gray-500"}`}>
                        {eventTypeLabels[event.event_type] || event.event_type}
                      </span>
                      <span className="text-xs text-muted-foreground">{formatDate(event.event_date)}</span>
                    </div>
                    <Link
                      href={`/policies/${event.policy_id}`}
                      className="block text-sm font-medium text-primary hover:underline"
                    >
                      {event.title}
                    </Link>
                    {event.issuer_names.length > 0 && (
                      <p className="text-xs text-muted-foreground">
                        发文机关: {event.issuer_names.join("、")}
                      </p>
                    )}
                    {(event.topics.length > 0 || event.industries.length > 0) && (
                      <div className="flex flex-wrap gap-1">
                        {event.topics.map((topic) => (
                          <span key={topic} className="inline-flex items-center rounded-md bg-blue-100 px-2 py-0.5 text-xs text-blue-800 dark:bg-blue-900 dark:text-blue-300">
                            {topic}
                          </span>
                        ))}
                        {event.industries.map((industry) => (
                          <span key={industry} className="inline-flex items-center rounded-md bg-purple-100 px-2 py-0.5 text-xs text-purple-800 dark:bg-purple-900 dark:text-purple-300">
                            {industry}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
