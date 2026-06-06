"use client"

import { useState } from "react"
import { useParams, useRouter } from "next/navigation"
import Link from "next/link"
import {
  ArrowLeft,
  FileText,
  BookOpen,
  Tags,
  TrendingUp,
  GitBranch,
  Clock,
  Paperclip,
  History,
  CheckSquare,
} from "lucide-react"
import { PageHeader } from "@/components/common/page-header"
import { Loading } from "@/components/common/loading"
import { ErrorState } from "@/components/common/error-state"
import { EmptyState } from "@/components/common/empty-state"
import { usePolicy, usePolicyReview } from "@/hooks/use-api"
import { formatDate, formatDateTime, truncate } from "@/lib/utils"
import type { PolicyClassification, PolicyRelation, PolicyIssuerLink, PolicyAttachment } from "@/types"

const tabs = [
  { key: "overview", label: "概览", icon: FileText },
  { key: "content", label: "内容", icon: BookOpen },
  { key: "classification", label: "分类", icon: Tags },
  { key: "evidence", label: "证据", icon: TrendingUp },
  { key: "relations", label: "关联", icon: GitBranch },
  { key: "timeline", label: "时间线", icon: Clock },
  { key: "attachments", label: "附件", icon: Paperclip },
  { key: "versions", label: "版本", icon: History },
  { key: "review", label: "审核", icon: CheckSquare },
] as const

type TabKey = typeof tabs[number]["key"]

const legalLevelLabels: Record<string, string> = {
  law: "法律", administrative_regulation: "行政法规", departmental_rule: "部门规章",
  normative_document: "规范性文件", local_regulation: "地方性法规",
  judicial_interpretation: "司法解释", other: "其他",
}

const validityLabels: Record<string, string> = {
  effective: "有效", expired: "已废止", draft: "草案",
  repealed: "已废止", amended: "已修订",
}

const orientationLabels: Record<string, string> = {
  encouraging: "鼓励性", restrictive: "限制性", neutral: "中性", mandatory: "强制性",
}

export default function PolicyDetailPage() {
  const params = useParams()
  const router = useRouter()
  const policyId = params.policyId as string
  const [activeTab, setActiveTab] = useState<TabKey>("overview")

  const { data: policy, isLoading, error, refetch } = usePolicy(policyId)

  if (isLoading) return <Loading text="加载政策详情..." />
  if (error) return <ErrorState title="加载失败" message={error.message} onRetry={() => refetch()} />
  if (!policy) return <ErrorState title="政策不存在" message="未找到该政策" />

  return (
    <div className="space-y-6">
      <PageHeader
        title={policy.policy_title}
        description={`${legalLevelLabels[policy.legal_level] || policy.legal_level} · ${policy.document_number || "无文号"}`}
        actions={
          <button
            onClick={() => router.back()}
            className="inline-flex items-center gap-2 rounded-md border border-input px-4 py-2 text-sm font-medium hover:bg-accent transition-colors"
          >
            <ArrowLeft className="h-4 w-4" />
            返回
          </button>
        }
      />

      {/* Status Bar */}
      <div className="flex flex-wrap items-center gap-3">
        <ValidityBadge status={policy.validity_status} />
        <span className="text-sm text-muted-foreground">效力级别: {legalLevelLabels[policy.legal_level] || policy.legal_level}</span>
        <span className="text-sm text-muted-foreground">政策取向: {orientationLabels[policy.policy_orientation] || policy.policy_orientation}</span>
        {policy.is_jointly_issued && <span className="inline-flex items-center rounded-full bg-purple-100 px-2.5 py-0.5 text-xs font-medium text-purple-800 dark:bg-purple-900 dark:text-purple-300">联合发文</span>}
        {policy.is_draft && <span className="inline-flex items-center rounded-full bg-yellow-100 px-2.5 py-0.5 text-xs font-medium text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300">征求意见稿</span>}
        <span className="text-sm text-muted-foreground">发布日期: {formatDate(policy.publish_date)}</span>
      </div>

      {/* Tabs */}
      <div className="border-b border-border">
        <nav className="flex gap-1 -mb-px overflow-x-auto">
          {tabs.map((tab) => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`inline-flex items-center gap-2 border-b-2 px-4 py-2.5 text-sm font-medium transition-colors whitespace-nowrap ${
                activeTab === tab.key
                  ? "border-primary text-primary"
                  : "border-transparent text-muted-foreground hover:text-foreground hover:border-border"
              }`}
            >
              <tab.icon className="h-4 w-4" />
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      <div className="rounded-lg border border-border bg-card p-6">
        {activeTab === "overview" && <OverviewTab policy={policy} />}
        {activeTab === "content" && <ContentTab policy={policy} />}
        {activeTab === "classification" && <ClassificationTab classifications={policy.classifications} />}
        {activeTab === "evidence" && <EvidenceTab policyId={policyId} />}
        {activeTab === "relations" && <RelationsTab relations={policy.relations} />}
        {activeTab === "timeline" && <TimelineTab policy={policy} />}
        {activeTab === "attachments" && <AttachmentsTab attachments={policy.attachments} />}
        {activeTab === "versions" && <VersionsTab policy={policy} />}
        {activeTab === "review" && <ReviewTab policy={policy} onRefresh={() => refetch()} />}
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

function OverviewTab({ policy }: { policy: any }) {
  const fields = [
    { label: "政策标题", value: policy.policy_title },
    { label: "简称", value: policy.short_title || "-" },
    { label: "文号", value: policy.document_number || "-" },
    { label: "文档类型", value: policy.document_type },
    { label: "效力级别", value: legalLevelLabels[policy.legal_level] || policy.legal_level },
    { label: "有效性", value: validityLabels[policy.validity_status] || policy.validity_status },
    { label: "政策取向", value: orientationLabels[policy.policy_orientation] || policy.policy_orientation },
    { label: "政策强度评分", value: policy.policy_intensity_score != null ? String(policy.policy_intensity_score) : "-" },
    { label: "发布日期", value: formatDate(policy.publish_date) },
    { label: "发文日期", value: formatDate(policy.issue_date) },
    { label: "生效日期", value: formatDate(policy.effective_date) },
    { label: "失效日期", value: formatDate(policy.expiry_date) },
    { label: "联合发文", value: policy.is_jointly_issued ? "是" : "否" },
    { label: "征求意见稿", value: policy.is_draft ? "是" : "否" },
    { label: "示例数据", value: policy.is_sample ? "是" : "否" },
    { label: "审核状态", value: policy.manual_review_status },
    { label: "来源URL", value: policy.source_url ? <a href={policy.source_url} target="_blank" rel="noopener noreferrer" className="text-primary hover:underline break-all">{policy.source_url}</a> : "-" },
    { label: "创建时间", value: formatDateTime(policy.created_at) },
    { label: "更新时间", value: formatDateTime(policy.updated_at) },
  ]

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2">
        {fields.map((field) => (
          <div key={field.label} className="space-y-1">
            <p className="text-xs font-medium text-muted-foreground">{field.label}</p>
            <div className="text-sm">{field.value}</div>
          </div>
        ))}
      </div>

      {/* Issuers */}
      {policy.issuers && policy.issuers.length > 0 && (
        <div className="space-y-3">
          <h3 className="text-sm font-medium">发文机关</h3>
          <div className="grid gap-2 sm:grid-cols-2">
            {policy.issuers.map((issuer: PolicyIssuerLink, idx: number) => (
              <div key={idx} className="flex items-center gap-3 rounded-md border border-border p-3">
                <div className="flex-1">
                  <p className="text-sm font-medium">{issuer.canonical_name || issuer.issuer_id}</p>
                  {issuer.short_name && <p className="text-xs text-muted-foreground">{issuer.short_name}</p>}
                  <p className="text-xs text-muted-foreground">角色: {issuer.role} · 置信度: {(issuer.confidence * 100).toFixed(1)}%</p>
                </div>
                {issuer.verified ? (
                  <span className="inline-flex items-center rounded-full bg-green-100 px-2 py-0.5 text-xs font-medium text-green-800 dark:bg-green-900 dark:text-green-300">已验证</span>
                ) : (
                  <span className="inline-flex items-center rounded-full bg-yellow-100 px-2 py-0.5 text-xs font-medium text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300">待验证</span>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function ContentTab({ policy }: { policy: any }) {
  if (!policy.document_title && !policy.source_url) {
    return <EmptyState title="暂无内容" description="该政策尚未提取文本内容" />
  }

  return (
    <div className="space-y-4">
      {policy.document_title && (
        <div>
          <p className="text-xs font-medium text-muted-foreground">文档标题</p>
          <p className="text-sm">{policy.document_title}</p>
        </div>
      )}
      {policy.source_url && (
        <div>
          <p className="text-xs font-medium text-muted-foreground">来源链接</p>
          <a href={policy.source_url} target="_blank" rel="noopener noreferrer" className="text-sm text-primary hover:underline break-all">
            {policy.source_url}
          </a>
        </div>
      )}
      <EmptyState title="文本内容" description="完整文本内容将在后续版本中支持显示" />
    </div>
  )
}

function ClassificationTab({ classifications }: { classifications?: PolicyClassification[] }) {
  if (!classifications || classifications.length === 0) {
    return <EmptyState title="暂无分类" description="该政策尚未进行分类标注" />
  }

  const typeLabels: Record<string, string> = {
    topic: "主题", tool: "工具类型", target: "调控对象", industry: "行业", region: "地区",
  }

  const grouped = classifications.reduce((acc, cls) => {
    const type = cls.classification_type
    if (!acc[type]) acc[type] = []
    acc[type].push(cls)
    return acc
  }, {} as Record<string, PolicyClassification[]>)

  return (
    <div className="space-y-6">
      {Object.entries(grouped).map(([type, items]) => (
        <div key={type} className="space-y-3">
          <h3 className="text-sm font-medium">{typeLabels[type] || type}</h3>
          <div className="flex flex-wrap gap-2">
            {items.map((cls) => (
              <div
                key={cls.classification_id}
                className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2"
              >
                <span className="text-sm">{cls.classification_label}</span>
                <span className={`text-xs font-medium ${cls.confidence >= 0.8 ? "text-green-600" : cls.confidence >= 0.5 ? "text-yellow-600" : "text-red-600"}`}>
                  {(cls.confidence * 100).toFixed(0)}%
                </span>
                {cls.verified && (
                  <span className="inline-flex items-center rounded-full bg-green-100 px-1.5 py-0.5 text-xs text-green-800 dark:bg-green-900 dark:text-green-300">✓</span>
                )}
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}

function EvidenceTab({ policyId }: { policyId: string }) {
  return (
    <EmptyState
      title="证据片段"
      description="政策解析完成后，将自动提取关联的证据片段"
      action={
        <Link
          href={`/search?query=&mode=semantic`}
          className="inline-flex items-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
        >
          搜索证据
        </Link>
      }
    />
  )
}

function RelationsTab({ relations }: { relations?: PolicyRelation[] }) {
  if (!relations || relations.length === 0) {
    return <EmptyState title="暂无关联" description="该政策尚未建立关联关系" />
  }

  const relationTypeLabels: Record<string, string> = {
    amends: "修订", repeals: "废止", implements: "实施", references: "引用",
    supersedes: "替代", cites: "引述", based_on: "依据",
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border text-left text-muted-foreground">
            <th className="px-4 py-3 font-medium">关联类型</th>
            <th className="px-4 py-3 font-medium">关联政策</th>
            <th className="px-4 py-3 font-medium">置信度</th>
            <th className="px-4 py-3 font-medium">解析状态</th>
            <th className="px-4 py-3 font-medium">验证</th>
          </tr>
        </thead>
        <tbody>
          {relations.map((rel) => (
            <tr key={rel.relation_id} className="border-b border-border last:border-0 hover:bg-accent/50 transition-colors">
              <td className="px-4 py-3">
                <span className="inline-flex items-center rounded-full bg-blue-100 px-2.5 py-0.5 text-xs font-medium text-blue-800 dark:bg-blue-900 dark:text-blue-300">
                  {relationTypeLabels[rel.relation_type] || rel.relation_type}
                </span>
              </td>
              <td className="px-4 py-3">
                {rel.target_policy_id ? (
                  <Link href={`/policies/${rel.target_policy_id}`} className="font-medium text-primary hover:underline">
                    {rel.referenced_title || truncate(rel.target_policy_id, 12)}
                  </Link>
                ) : (
                  <span className="text-muted-foreground">{rel.referenced_title || "未解析"}</span>
                )}
              </td>
              <td className="px-4 py-3">
                <span className={`text-xs font-medium ${rel.confidence >= 0.8 ? "text-green-600" : rel.confidence >= 0.5 ? "text-yellow-600" : "text-red-600"}`}>
                  {(rel.confidence * 100).toFixed(1)}%
                </span>
              </td>
              <td className="px-4 py-3">
                <span className="inline-flex items-center rounded-full bg-muted px-2.5 py-0.5 text-xs font-medium">
                  {rel.resolution_status === "resolved" ? "已解析" : rel.resolution_status === "unresolved" ? "未解析" : rel.resolution_status}
                </span>
              </td>
              <td className="px-4 py-3">
                {rel.verified ? (
                  <span className="text-green-600 text-xs">已验证</span>
                ) : (
                  <span className="text-yellow-600 text-xs">待验证</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function TimelineTab({ policy }: { policy: any }) {
  const events = [
    { date: policy.publish_date, label: "发布日期" },
    { date: policy.issue_date, label: "发文日期" },
    { date: policy.effective_date, label: "生效日期" },
    { date: policy.expiry_date, label: "失效日期" },
    { date: policy.created_at, label: "入库时间" },
    { date: policy.updated_at, label: "更新时间" },
  ].filter((e) => e.date)

  if (events.length === 0) {
    return <EmptyState title="暂无时间线" description="该政策暂无日期信息" />
  }

  return (
    <div className="space-y-4">
      {events.map((event, idx) => (
        <div key={idx} className="flex items-start gap-4">
          <div className="flex flex-col items-center">
            <div className="rounded-full bg-primary/20 p-1.5">
              <div className="h-2 w-2 rounded-full bg-primary" />
            </div>
            {idx < events.length - 1 && <div className="w-px h-8 bg-border" />}
          </div>
          <div className="space-y-1 pb-4">
            <p className="text-sm font-medium">{event.label}</p>
            <p className="text-xs text-muted-foreground">{formatDateTime(event.date!)}</p>
          </div>
        </div>
      ))}
    </div>
  )
}

function AttachmentsTab({ attachments }: { attachments?: PolicyAttachment[] }) {
  if (!attachments || attachments.length === 0) {
    return <EmptyState title="暂无附件" description="该政策暂无关联附件" />
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border text-left text-muted-foreground">
            <th className="px-4 py-3 font-medium">文件名</th>
            <th className="px-4 py-3 font-medium">类型</th>
            <th className="px-4 py-3 font-medium">MIME类型</th>
            <th className="px-4 py-3 font-medium">大小</th>
            <th className="px-4 py-3 font-medium">处理状态</th>
            <th className="px-4 py-3 font-medium">链接</th>
          </tr>
        </thead>
        <tbody>
          {attachments.map((att) => (
            <tr key={att.attachment_id} className="border-b border-border last:border-0 hover:bg-accent/50 transition-colors">
              <td className="px-4 py-3 font-medium">{att.file_name || "-"}</td>
              <td className="px-4 py-3">{att.attachment_type}</td>
              <td className="px-4 py-3 text-xs text-muted-foreground">{att.mime_type || "-"}</td>
              <td className="px-4 py-3">{att.file_size ? `${(att.file_size / 1024).toFixed(1)} KB` : "-"}</td>
              <td className="px-4 py-3">
                <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${
                  att.processing_status === "completed" ? "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300" :
                  att.processing_status === "pending" ? "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300" :
                  "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300"
                }`}>
                  {att.processing_status === "completed" ? "已完成" : att.processing_status === "pending" ? "待处理" : att.processing_status}
                </span>
              </td>
              <td className="px-4 py-3">
                {att.source_url ? (
                  <a href={att.source_url} target="_blank" rel="noopener noreferrer" className="text-primary hover:underline text-xs">查看</a>
                ) : "-"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function VersionsTab({ policy }: { policy: any }) {
  return (
    <EmptyState title="版本历史" description="政策版本管理功能将在后续版本中支持" />
  )
}

function ReviewTab({ policy, onRefresh }: { policy: any; onRefresh: () => void }) {
  const reviewMutation = usePolicyReview()
  const [reviewStatus, setReviewStatus] = useState(policy.manual_review_status || "")
  const [reviewNotes, setReviewNotes] = useState("")

  const handleSubmitReview = (status: string) => {
    reviewMutation.mutate(
      { id: policy.policy_id, data: { manual_review_status: status, review_notes: reviewNotes } },
      { onSuccess: () => onRefresh() }
    )
  }

  return (
    <div className="space-y-6">
      <div className="space-y-4">
        <h3 className="text-sm font-medium">审核操作</h3>
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1">
            <p className="text-xs font-medium text-muted-foreground">当前审核状态</p>
            <p className="text-sm">{policy.manual_review_status || "待审核"}</p>
          </div>
          <div className="space-y-1">
            <p className="text-xs font-medium text-muted-foreground">政策强度评分</p>
            <p className="text-sm">{policy.policy_intensity_score ?? "-"}</p>
          </div>
        </div>
      </div>

      <div className="space-y-3">
        <label className="text-xs font-medium text-muted-foreground">审核备注</label>
        <textarea
          value={reviewNotes}
          onChange={(e) => setReviewNotes(e.target.value)}
          placeholder="输入审核备注..."
          className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring min-h-[80px]"
        />
      </div>

      {/* Classification Review */}
      {policy.classifications && policy.classifications.length > 0 && (
        <div className="space-y-3">
          <h3 className="text-sm font-medium">分类审核</h3>
          <div className="space-y-2">
            {policy.classifications.map((cls: PolicyClassification) => (
              <div key={cls.classification_id} className="flex items-center justify-between rounded-md border border-border p-3">
                <div className="flex items-center gap-3">
                  <span className="text-xs text-muted-foreground">{cls.classification_type}</span>
                  <span className="text-sm">{cls.classification_label}</span>
                  <span className={`text-xs ${cls.confidence >= 0.8 ? "text-green-600" : "text-yellow-600"}`}>
                    {(cls.confidence * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => {
                      reviewMutation.mutate(
                        { id: policy.policy_id, data: { classification_id: cls.classification_id, action: "confirm" } },
                        { onSuccess: () => onRefresh() }
                      )
                    }}
                    className="rounded-md bg-green-100 px-2 py-1 text-xs font-medium text-green-800 hover:bg-green-200 dark:bg-green-900 dark:text-green-300 dark:hover:bg-green-800 transition-colors"
                  >
                    确认
                  </button>
                  <button
                    onClick={() => {
                      reviewMutation.mutate(
                        { id: policy.policy_id, data: { classification_id: cls.classification_id, action: "reject" } },
                        { onSuccess: () => onRefresh() }
                      )
                    }}
                    className="rounded-md bg-red-100 px-2 py-1 text-xs font-medium text-red-800 hover:bg-red-200 dark:bg-red-900 dark:text-red-300 dark:hover:bg-red-800 transition-colors"
                  >
                    驳回
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="flex items-center gap-3 pt-4 border-t border-border">
        <button
          onClick={() => handleSubmitReview("approved")}
          disabled={reviewMutation.isPending}
          className="inline-flex items-center gap-2 rounded-md bg-green-600 px-4 py-2 text-sm font-medium text-white hover:bg-green-700 disabled:opacity-50 transition-colors"
        >
          通过审核
        </button>
        <button
          onClick={() => handleSubmitReview("rejected")}
          disabled={reviewMutation.isPending}
          className="inline-flex items-center gap-2 rounded-md bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-50 transition-colors"
        >
          驳回
        </button>
        <button
          onClick={() => handleSubmitReview("pending")}
          disabled={reviewMutation.isPending}
          className="inline-flex items-center gap-2 rounded-md border border-input px-4 py-2 text-sm font-medium hover:bg-accent disabled:opacity-50 transition-colors"
        >
          重置为待审核
        </button>
      </div>
    </div>
  )
}
