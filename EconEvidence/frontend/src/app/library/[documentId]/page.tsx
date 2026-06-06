"use client"

import { useState } from "react"
import { useParams, useRouter } from "next/navigation"
import Link from "next/link"
import {
  ArrowLeft,
  FileText,
  BookOpen,
  Layers,
  TrendingUp,
  Network,
  GitBranch,
  Shield,
} from "lucide-react"
import { PageHeader } from "@/components/common/page-header"
import { StatusBadge } from "@/components/common/status-badge"
import { AccessPolicyBadge } from "@/components/common/access-policy-badge"
import { Loading } from "@/components/common/loading"
import { ErrorState } from "@/components/common/error-state"
import { EmptyState } from "@/components/common/empty-state"
import {
  useDocument,
  useDocumentVersions,
  useDocumentSections,
  useDocumentEntities,
} from "@/hooks/use-api"
import { formatDate, formatDateTime, getDocumentTypeLabel, truncate } from "@/lib/utils"
import type { DocumentSectionResponse, EntityMentionResponse, DocumentVersionResponse } from "@/types"

const tabs = [
  { key: "overview", label: "概览", icon: FileText },
  { key: "content", label: "内容", icon: BookOpen },
  { key: "sections", label: "章节", icon: Layers },
  { key: "evidence", label: "证据", icon: TrendingUp },
  { key: "entities", label: "实体", icon: Network },
  { key: "versions", label: "版本", icon: GitBranch },
  { key: "provenance", label: "来源链", icon: Shield },
] as const

type TabKey = typeof tabs[number]["key"]

export default function DocumentDetailPage() {
  const params = useParams()
  const router = useRouter()
  const documentId = params.documentId as string
  const [activeTab, setActiveTab] = useState<TabKey>("overview")

  const { data: doc, isLoading, error, refetch } = useDocument(documentId)
  const { data: versions } = useDocumentVersions(documentId)
  const { data: sections } = useDocumentSections(documentId)
  const { data: entities } = useDocumentEntities(documentId)

  if (isLoading) return <Loading text="加载文档详情..." />
  if (error) return <ErrorState title="加载失败" message={error.message} onRetry={() => refetch()} />
  if (!doc) return <ErrorState title="文档不存在" message="未找到该文档" />

  return (
    <div className="space-y-6">
      <PageHeader
        title={doc.title}
        description={`${getDocumentTypeLabel(doc.document_type)} · ${doc.source_name ?? "未知来源"}`}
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
        <StatusBadge status={doc.status} />
        <AccessPolicyBadge policy={doc.access_policy} />
        <span className="text-sm text-muted-foreground">发布日期: {formatDate(doc.published_date)}</span>
        <span className="text-sm text-muted-foreground">导入时间: {formatDateTime(doc.created_at)}</span>
      </div>

      {/* Tabs */}
      <div className="border-b border-border">
        <nav className="flex gap-1 -mb-px">
          {tabs.map((tab) => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`inline-flex items-center gap-2 border-b-2 px-4 py-2.5 text-sm font-medium transition-colors ${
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
        {activeTab === "overview" && <OverviewTab doc={doc} />}
        {activeTab === "content" && <ContentTab sections={sections} />}
        {activeTab === "sections" && <SectionsTab sections={sections} />}
        {activeTab === "evidence" && <EvidenceTab documentId={documentId} />}
        {activeTab === "entities" && <EntitiesTab entities={entities} />}
        {activeTab === "versions" && <VersionsTab versions={versions} />}
        {activeTab === "provenance" && <ProvenanceTab doc={doc} />}
      </div>
    </div>
  )
}

function OverviewTab({ doc }: { doc: any }) {
  const fields = [
    { label: "标题", value: doc.title },
    { label: "类型", value: getDocumentTypeLabel(doc.document_type) },
    { label: "来源", value: doc.source_name ?? "-" },
    { label: "发布机构", value: "-" },
    { label: "作者", value: "-" },
    { label: "文号", value: "-" },
    { label: "发布日期", value: formatDate(doc.published_date) },
    { label: "URL", value: doc.file_url ? <a href={doc.file_url} target="_blank" rel="noopener noreferrer" className="text-primary hover:underline break-all">{doc.file_url}</a> : "-" },
    { label: "文件名", value: "-" },
    { label: "版本", value: "-" },
    { label: "内容指纹", value: doc.content_hash ? <span className="font-mono text-xs break-all">{doc.content_hash}</span> : "-" },
    { label: "访问策略", value: <AccessPolicyBadge policy={doc.access_policy} /> },
    { label: "处理状态", value: <StatusBadge status={doc.status} /> },
    { label: "语言", value: doc.language ?? "-" },
    { label: "文件大小", value: doc.file_size ? `${(doc.file_size / 1024).toFixed(1)} KB` : "-" },
  ]

  return (
    <div className="grid gap-4 sm:grid-cols-2">
      {fields.map((field) => (
        <div key={field.label} className="space-y-1">
          <p className="text-xs font-medium text-muted-foreground">{field.label}</p>
          <div className="text-sm">{field.value}</div>
        </div>
      ))}
    </div>
  )
}

function ContentTab({ sections }: { sections?: DocumentSectionResponse[] }) {
  if (!sections || sections.length === 0) {
    return <EmptyState title="暂无内容" description="该文档尚未解析出内容" />
  }

  return (
    <div className="space-y-6">
      {sections
        .sort((a, b) => a.order - b.order)
        .map((section) => (
          <div key={section.id} className="space-y-2">
            <div className="flex items-center gap-2">
              {section.page_number && (
                <span className="inline-flex items-center rounded bg-muted px-2 py-0.5 text-xs font-medium">
                  第 {section.page_number} 页
                </span>
              )}
              <h4 className="text-sm font-medium">{section.title}</h4>
              <span className="text-xs text-muted-foreground">{section.section_type}</span>
            </div>
            <div className="rounded-md bg-muted/50 p-4 text-sm leading-relaxed whitespace-pre-wrap">
              {section.content}
            </div>
          </div>
        ))}
    </div>
  )
}

function SectionsTab({ sections }: { sections?: DocumentSectionResponse[] }) {
  if (!sections || sections.length === 0) {
    return <EmptyState title="暂无章节" description="该文档尚未解析出章节结构" />
  }

  const sorted = [...sections].sort((a, b) => a.order - b.order)
  const topLevel = sorted.filter((s) => !s.parent_section_id)
  const getChildren = (parentId: string) => sorted.filter((s) => s.parent_section_id === parentId)

  const renderSection = (section: DocumentSectionResponse, depth: number = 0) => {
    const children = getChildren(section.id)
    return (
      <div key={section.id}>
        <div
          className="flex items-center gap-3 rounded-md px-3 py-2 hover:bg-accent/50 transition-colors"
          style={{ paddingLeft: `${depth * 24 + 12}px` }}
        >
          <Layers className="h-4 w-4 text-muted-foreground flex-shrink-0" />
          <span className="text-sm font-medium flex-1">{section.title}</span>
          <span className="text-xs text-muted-foreground">{section.section_type}</span>
          {section.page_number && (
            <span className="text-xs text-muted-foreground">第 {section.page_number} 页</span>
          )}
        </div>
        {children.map((child) => renderSection(child, depth + 1))}
      </div>
    )
  }

  return <div className="space-y-1">{topLevel.map((s) => renderSection(s))}</div>
}

function EvidenceTab({ documentId }: { documentId: string }) {
  // Evidence is loaded via the document detail which includes evidence data
  // For now, we show a placeholder since the API doesn't have a direct document evidence list endpoint
  // The document detail may include evidence in the future
  return (
    <EmptyState
      title="证据片段"
      description="文档解析完成后，将自动提取证据片段。证据片段包括统计数据、趋势、对比、因果等类型。"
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

function EntitiesTab({ entities }: { entities?: EntityMentionResponse[] }) {
  if (!entities || entities.length === 0) {
    return <EmptyState title="暂无实体" description="该文档尚未提取出实体信息" />
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border text-left text-muted-foreground">
            <th className="px-4 py-3 font-medium">实体名称</th>
            <th className="px-4 py-3 font-medium">类型</th>
            <th className="px-4 py-3 font-medium">上下文</th>
            <th className="px-4 py-3 font-medium">置信度</th>
          </tr>
        </thead>
        <tbody>
          {entities.map((entity) => (
            <tr key={entity.id} className="border-b border-border last:border-0 hover:bg-accent/50 transition-colors">
              <td className="px-4 py-3">
                <Link href={`/entities?type=${entity.entity_type}`} className="font-medium text-primary hover:underline">
                  {entity.entity_name}
                </Link>
              </td>
              <td className="px-4 py-3">
                <span className="inline-flex items-center rounded-full bg-muted px-2.5 py-0.5 text-xs font-medium">
                  {getEntityTypeLabel(entity.entity_type)}
                </span>
              </td>
              <td className="px-4 py-3 max-w-[400px] truncate text-muted-foreground">{entity.context}</td>
              <td className="px-4 py-3">
                <span className={`text-xs font-medium ${entity.confidence >= 0.8 ? "text-green-600" : entity.confidence >= 0.5 ? "text-yellow-600" : "text-red-600"}`}>
                  {(entity.confidence * 100).toFixed(1)}%
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function VersionsTab({ versions }: { versions?: any[] }) {
  if (!versions || versions.length === 0) {
    return <EmptyState title="暂无版本" description="该文档暂无版本记录" />
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border text-left text-muted-foreground">
            <th className="px-4 py-3 font-medium">版本号</th>
            <th className="px-4 py-3 font-medium">内容哈希</th>
            <th className="px-4 py-3 font-medium">创建时间</th>
            <th className="px-4 py-3 font-medium">变更说明</th>
          </tr>
        </thead>
        <tbody>
          {versions.map((version, idx) => (
            <tr key={version.id} className="border-b border-border last:border-0 hover:bg-accent/50 transition-colors">
              <td className="px-4 py-3">
                <span className="inline-flex items-center gap-2">
                  v{version.version ?? idx + 1}
                  {idx === 0 && (
                    <span className="inline-flex items-center rounded-full bg-green-100 px-2 py-0.5 text-xs font-medium text-green-800 dark:bg-green-900 dark:text-green-300">
                      当前
                    </span>
                  )}
                </span>
              </td>
              <td className="px-4 py-3 font-mono text-xs">{truncate(version.content_hash ?? "-", 16)}</td>
              <td className="px-4 py-3">{formatDateTime(version.created_at)}</td>
              <td className="px-4 py-3 text-muted-foreground">{version.change_summary ?? "-"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function ProvenanceTab({ doc }: { doc: any }) {
  const fields = [
    { label: "来源", value: doc.source_name ?? "-" },
    { label: "URL", value: doc.file_url ? <a href={doc.file_url} target="_blank" rel="noopener noreferrer" className="text-primary hover:underline break-all">{doc.file_url}</a> : "-" },
    { label: "获取方式", value: "-" },
    { label: "获取时间", value: formatDateTime(doc.created_at) },
    { label: "解析器", value: "-" },
    { label: "解析器版本", value: "-" },
    { label: "内容哈希", value: doc.content_hash ? <span className="font-mono text-xs break-all">{doc.content_hash}</span> : "-" },
  ]

  return (
    <div className="space-y-4">
      <h3 className="text-sm font-medium">数据来源链</h3>
      <div className="grid gap-4 sm:grid-cols-2">
        {fields.map((field) => (
          <div key={field.label} className="space-y-1">
            <p className="text-xs font-medium text-muted-foreground">{field.label}</p>
            <div className="text-sm">{field.value}</div>
          </div>
        ))}
      </div>
    </div>
  )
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
