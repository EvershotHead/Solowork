"use client"

import { useState, useRef, useCallback } from "react"
import Link from "next/link"
import {
  Upload,
  LinkIcon,
  Database,
  FileText,
  CheckCircle,
  AlertCircle,
  Loader2,
  X,
} from "lucide-react"
import { PageHeader } from "@/components/common/page-header"
import { StatusBadge } from "@/components/common/status-badge"
import { Loading } from "@/components/common/loading"
import { EmptyState } from "@/components/common/empty-state"
import { useUploadFile, useImportUrl, useImportSamples, useIngestionJobs } from "@/hooks/use-api"
import { formatDateTime, truncate } from "@/lib/utils"
import type { DocumentType, AccessPolicy } from "@/types"

const documentTypes: { value: DocumentType; label: string }[] = [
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

const accessPolicies: { value: AccessPolicy; label: string }[] = [
  { value: "public", label: "公开" },
  { value: "restricted", label: "受限" },
  { value: "private", label: "私有" },
]

type IngestTab = "upload" | "url" | "sample"

export default function IngestPage() {
  const [activeTab, setActiveTab] = useState<IngestTab>("upload")
  const [result, setResult] = useState<{ document_id: string; job_id: string; message: string } | null>(null)
  const [resultError, setResultError] = useState<string | null>(null)

  const uploadMutation = useUploadFile()
  const urlMutation = useImportUrl()
  const sampleMutation = useImportSamples()

  const handleUploadSuccess = (data: any) => {
    setResult(data)
    setResultError(null)
  }

  const handleError = (err: Error) => {
    setResultError(err.message)
    setResult(null)
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="数据导入"
        description="上传文件、导入URL或加载示例数据"
      />

      {/* Tabs */}
      <div className="border-b border-border">
        <nav className="flex gap-1 -mb-px">
          {([
            { key: "upload", label: "上传文件", icon: Upload },
            { key: "url", label: "导入URL", icon: LinkIcon },
            { key: "sample", label: "加载示例", icon: Database },
          ] as const).map((tab) => (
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

      {/* Result Banner */}
      {(result || resultError) && (
        <div className={`rounded-lg border p-4 flex items-start gap-3 ${resultError ? "border-red-200 bg-red-50 dark:border-red-900 dark:bg-red-950" : "border-green-200 bg-green-50 dark:border-green-900 dark:bg-green-950"}`}>
          {resultError ? (
            <AlertCircle className="h-5 w-5 text-red-600 dark:text-red-400 flex-shrink-0 mt-0.5" />
          ) : (
            <CheckCircle className="h-5 w-5 text-green-600 dark:text-green-400 flex-shrink-0 mt-0.5" />
          )}
          <div className="flex-1">
            {resultError ? (
              <p className="text-sm text-red-800 dark:text-red-300">{resultError}</p>
            ) : result && (
              <div className="space-y-1">
                <p className="text-sm font-medium text-green-800 dark:text-green-300">{result.message}</p>
                <p className="text-xs text-green-700 dark:text-green-400">
                  文档ID: {result.document_id} · 任务ID: {result.job_id}
                </p>
                <Link
                  href={`/library/${result.document_id}`}
                  className="text-xs text-green-700 dark:text-green-400 hover:underline"
                >
                  查看文档详情 →
                </Link>
              </div>
            )}
          </div>
          <button onClick={() => { setResult(null); setResultError(null) }} className="text-muted-foreground hover:text-foreground">
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {/* Tab Content */}
      <div className="rounded-lg border border-border bg-card p-6">
        {activeTab === "upload" && (
          <UploadFileTab
            onUpload={async (file, data) => {
              try {
                const result = await uploadMutation.mutateAsync({ file, data })
                handleUploadSuccess(result)
              } catch (err: any) {
                handleError(err)
              }
            }}
            isLoading={uploadMutation.isPending}
          />
        )}
        {activeTab === "url" && (
          <ImportUrlTab
            onImport={async (data) => {
              try {
                const result = await urlMutation.mutateAsync(data)
                handleUploadSuccess(result)
              } catch (err: any) {
                handleError(err)
              }
            }}
            isLoading={urlMutation.isPending}
          />
        )}
        {activeTab === "sample" && (
          <LoadSampleTab
            onLoad={async (data) => {
              try {
                const result = await sampleMutation.mutateAsync(data)
                handleUploadSuccess(result)
              } catch (err: any) {
                handleError(err)
              }
            }}
            isLoading={sampleMutation.isPending}
          />
        )}
      </div>

      {/* Recent Jobs */}
      <RecentJobs />
    </div>
  )
}

function UploadFileTab({
  onUpload,
  isLoading,
}: {
  onUpload: (file: File, data: Record<string, string>) => Promise<void>
  isLoading: boolean
}) {
  const [file, setFile] = useState<File | null>(null)
  const [docType, setDocType] = useState<DocumentType>("policy")
  const [title, setTitle] = useState("")
  const [source, setSource] = useState("")
  const [accessPolicy, setAccessPolicy] = useState<AccessPolicy>("public")
  const [tags, setTags] = useState("")
  const [dragOver, setDragOver] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setDragOver(false)
    const droppedFile = e.dataTransfer.files[0]
    if (droppedFile) setFile(droppedFile)
  }, [])

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!file) return
    onUpload(file, {
      document_type: docType,
      title,
      source_id: source,
      access_policy: accessPolicy,
      tags,
    })
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {/* Drag and Drop Area */}
      <div
        onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        className={`flex flex-col items-center justify-center gap-3 rounded-lg border-2 border-dashed p-8 cursor-pointer transition-colors ${
          dragOver ? "border-primary bg-primary/5" : "border-border hover:border-primary/50"
        }`}
      >
        <Upload className="h-10 w-10 text-muted-foreground" />
        <div className="text-center">
          <p className="text-sm font-medium">拖拽文件到此处，或点击选择文件</p>
          <p className="text-xs text-muted-foreground mt-1">支持 PDF、Word、HTML、TXT 等格式</p>
        </div>
        {file && (
          <div className="flex items-center gap-2 rounded-md bg-muted px-3 py-1.5 text-sm">
            <FileText className="h-4 w-4" />
            <span>{file.name}</span>
            <span className="text-muted-foreground">({(file.size / 1024).toFixed(1)} KB)</span>
            <button
              type="button"
              onClick={(e) => { e.stopPropagation(); setFile(null) }}
              className="text-muted-foreground hover:text-foreground"
            >
              <X className="h-3 w-3" />
            </button>
          </div>
        )}
        <input
          ref={inputRef}
          type="file"
          className="hidden"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          accept=".pdf,.doc,.docx,.html,.htm,.txt,.md,.csv,.xlsx"
        />
      </div>

      {/* Form Fields */}
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <label className="text-sm font-medium">文档类型 *</label>
          <select
            value={docType}
            onChange={(e) => setDocType(e.target.value as DocumentType)}
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          >
            {documentTypes.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
        </div>
        <div className="space-y-2">
          <label className="text-sm font-medium">标题</label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="可选，留空将自动提取"
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
          />
        </div>
        <div className="space-y-2">
          <label className="text-sm font-medium">来源ID</label>
          <input
            type="text"
            value={source}
            onChange={(e) => setSource(e.target.value)}
            placeholder="可选"
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
          />
        </div>
        <div className="space-y-2">
          <label className="text-sm font-medium">访问策略</label>
          <select
            value={accessPolicy}
            onChange={(e) => setAccessPolicy(e.target.value as AccessPolicy)}
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          >
            {accessPolicies.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
        </div>
        <div className="space-y-2 sm:col-span-2">
          <label className="text-sm font-medium">标签</label>
          <input
            type="text"
            value={tags}
            onChange={(e) => setTags(e.target.value)}
            placeholder="多个标签用逗号分隔"
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
          />
        </div>
      </div>

      <button
        type="submit"
        disabled={!file || isLoading}
        className="inline-flex items-center gap-2 rounded-md bg-primary px-6 py-2.5 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {isLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
        {isLoading ? "上传中..." : "上传文件"}
      </button>
    </form>
  )
}

function ImportUrlTab({
  onImport,
  isLoading,
}: {
  onImport: (data: any) => Promise<void>
  isLoading: boolean
}) {
  const [url, setUrl] = useState("")
  const [docType, setDocType] = useState<DocumentType>("webpage")
  const [source, setSource] = useState("")
  const [accessPolicy, setAccessPolicy] = useState<AccessPolicy>("public")
  const [respectRobots, setRespectRobots] = useState(true)

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!url) return
    onImport({
      url,
      document_type: docType,
      source_id: source || undefined,
      access_policy: accessPolicy,
      metadata: respectRobots ? { respect_robots: "true" } : undefined,
    })
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2 sm:col-span-2">
          <label className="text-sm font-medium">URL *</label>
          <input
            type="url"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://example.com/document"
            required
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
          />
        </div>
        <div className="space-y-2">
          <label className="text-sm font-medium">文档类型</label>
          <select
            value={docType}
            onChange={(e) => setDocType(e.target.value as DocumentType)}
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          >
            {documentTypes.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
        </div>
        <div className="space-y-2">
          <label className="text-sm font-medium">来源ID</label>
          <input
            type="text"
            value={source}
            onChange={(e) => setSource(e.target.value)}
            placeholder="可选"
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
          />
        </div>
        <div className="space-y-2">
          <label className="text-sm font-medium">访问策略</label>
          <select
            value={accessPolicy}
            onChange={(e) => setAccessPolicy(e.target.value as AccessPolicy)}
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          >
            {accessPolicies.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
        </div>
        <div className="space-y-2">
          <label className="flex items-center gap-2 text-sm font-medium">
            <input
              type="checkbox"
              checked={respectRobots}
              onChange={(e) => setRespectRobots(e.target.checked)}
              className="rounded border-input"
            />
            遵守 robots.txt
          </label>
          <p className="text-xs text-muted-foreground">启用后将遵守目标网站的爬取规则</p>
        </div>
      </div>

      <button
        type="submit"
        disabled={!url || isLoading}
        className="inline-flex items-center gap-2 rounded-md bg-primary px-6 py-2.5 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {isLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <LinkIcon className="h-4 w-4" />}
        {isLoading ? "导入中..." : "导入URL"}
      </button>
    </form>
  )
}

function LoadSampleTab({
  onLoad,
  isLoading,
}: {
  onLoad: (data: any) => Promise<void>
  isLoading: boolean
}) {
  const samples = [
    { key: "policy", label: "加载示例政策文档", description: "导入一份示例政策文档，包含政策文本和结构化数据", icon: FileText },
    { key: "annual_report", label: "加载示例年报", description: "导入一份示例年度报告，包含财务数据和经营分析", icon: FileText },
    { key: "academic_paper", label: "加载示例学术论文", description: "导入一篇示例学术论文，包含研究方法和结论", icon: FileText },
  ]

  return (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground">
        加载预置的示例数据，快速体验平台功能。示例数据将作为标记数据导入到文档库中。
      </p>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {samples.map((sample) => (
          <div key={sample.key} className="rounded-lg border border-border p-4 space-y-3">
            <div className="flex items-center gap-3">
              <div className="rounded-md bg-muted p-2">
                <sample.icon className="h-5 w-5 text-muted-foreground" />
              </div>
              <h4 className="text-sm font-medium">{sample.label}</h4>
            </div>
            <p className="text-xs text-muted-foreground">{sample.description}</p>
            <button
              onClick={() => onLoad({ sample_type: sample.key })}
              disabled={isLoading}
              className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Database className="h-4 w-4" />}
              加载
            </button>
          </div>
        ))}
      </div>
      <div className="border-t border-border pt-4">
        <button
          onClick={() => onLoad({ sample_type: "all" })}
          disabled={isLoading}
          className="inline-flex items-center gap-2 rounded-md bg-primary px-6 py-2.5 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Database className="h-4 w-4" />}
          加载全部示例数据
        </button>
      </div>
    </div>
  )
}

function RecentJobs() {
  const { data, isLoading } = useIngestionJobs({ page: "1", page_size: "10" })

  return (
    <div className="rounded-lg border border-border bg-card">
      <div className="border-b border-border px-6 py-4">
        <h3 className="text-sm font-medium">最近导入任务</h3>
      </div>
      {isLoading ? (
        <Loading text="加载任务列表..." />
      ) : !data?.items?.length ? (
        <EmptyState title="暂无任务" description="导入文档后将在此显示处理进度" />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-left text-muted-foreground">
                <th className="px-6 py-3 font-medium">任务ID</th>
                <th className="px-6 py-3 font-medium">类型</th>
                <th className="px-6 py-3 font-medium">状态</th>
                <th className="px-6 py-3 font-medium">创建时间</th>
                <th className="px-6 py-3 font-medium">完成时间</th>
                <th className="px-6 py-3 font-medium">错误信息</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((job) => (
                <tr key={job.id} className="border-b border-border last:border-0 hover:bg-accent/50 transition-colors">
                  <td className="px-6 py-3 font-mono text-xs">{truncate(job.id, 8)}</td>
                  <td className="px-6 py-3">{job.job_type}</td>
                  <td className="px-6 py-3"><StatusBadge status={job.status} /></td>
                  <td className="px-6 py-3">{formatDateTime(job.created_at)}</td>
                  <td className="px-6 py-3">{formatDateTime(job.completed_at)}</td>
                  <td className="px-6 py-3 text-xs text-destructive max-w-[200px] truncate">
                    {job.error_message ?? "-"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
