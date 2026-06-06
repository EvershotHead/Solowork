"use client"

import { useState } from "react"
import {
  Plus,
  Pencil,
  TestTube2,
  Power,
  X,
  CheckCircle,
  AlertCircle,
  Loader2,
  Shield,
} from "lucide-react"
import { PageHeader } from "@/components/common/page-header"
import { SourceBadge } from "@/components/common/source-badge"
import { AccessPolicyBadge } from "@/components/common/access-policy-badge"
import { Loading } from "@/components/common/loading"
import { ErrorState } from "@/components/common/error-state"
import { EmptyState } from "@/components/common/empty-state"
import { useSources, useCreateSource, useUpdateSource, useTestSource } from "@/hooks/use-api"
import { formatDate, formatDateTime } from "@/lib/utils"
import type { SourceType, AccessPolicy, SourceResponse } from "@/types"

const sourceTypes: { value: SourceType; label: string }[] = [
  { value: "rss", label: "RSS" },
  { value: "web", label: "网页" },
  { value: "api", label: "API" },
  { value: "file", label: "文件" },
  { value: "manual", label: "手动" },
]

const accessPolicies: { value: AccessPolicy; label: string }[] = [
  { value: "public", label: "公开" },
  { value: "restricted", label: "受限" },
  { value: "private", label: "私有" },
]

const retrievalMethodLabels: Record<string, string> = {
  rss: "RSS订阅",
  web: "网页抓取",
  api: "API接口",
  file: "文件上传",
  manual: "手动录入",
}

export default function SourcesPage() {
  const { data, isLoading, error, refetch } = useSources({ page: "1", page_size: "100" })
  const createMutation = useCreateSource()
  const updateMutation = useUpdateSource()
  const testMutation = useTestSource()

  const [showForm, setShowForm] = useState(false)
  const [editingSource, setEditingSource] = useState<SourceResponse | null>(null)
  const [testResult, setTestResult] = useState<{ sourceId: string; success: boolean; message: string } | null>(null)

  // Form state
  const [formName, setFormName] = useState("")
  const [formType, setFormType] = useState<SourceType>("web")
  const [formUrl, setFormUrl] = useState("")
  const [formAccessPolicy, setFormAccessPolicy] = useState<AccessPolicy>("public")
  const [formDescription, setFormDescription] = useState("")

  const resetForm = () => {
    setFormName("")
    setFormType("web")
    setFormUrl("")
    setFormAccessPolicy("public")
    setFormDescription("")
    setEditingSource(null)
    setShowForm(false)
  }

  const openCreateForm = () => {
    resetForm()
    setShowForm(true)
  }

  const openEditForm = (source: SourceResponse) => {
    setEditingSource(source)
    setFormName(source.name)
    setFormType(source.type)
    setFormUrl(source.url ?? "")
    setFormAccessPolicy(source.access_policy)
    setFormDescription(source.description ?? "")
    setShowForm(true)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      if (editingSource) {
        await updateMutation.mutateAsync({
          id: editingSource.id,
          data: {
            name: formName,
            type: formType,
            url: formUrl || undefined,
            access_policy: formAccessPolicy,
            description: formDescription || undefined,
          },
        })
      } else {
        await createMutation.mutateAsync({
          name: formName,
          type: formType,
          url: formUrl || undefined,
          access_policy: formAccessPolicy,
          description: formDescription || undefined,
        })
      }
      resetForm()
    } catch {
      // Error handled by mutation state
    }
  }

  const handleTest = async (sourceId: string) => {
    setTestResult(null)
    try {
      const result = await testMutation.mutateAsync(sourceId)
      setTestResult({ sourceId, success: result.success, message: result.message })
    } catch (err: any) {
      setTestResult({ sourceId, success: false, message: err.message })
    }
  }

  const handleToggleEnabled = async (source: SourceResponse) => {
    const newStatus = source.status === "active" ? "disabled" : "active"
    await updateMutation.mutateAsync({
      id: source.id,
      data: { ...source, status: newStatus } as any,
    })
  }

  if (isLoading) return <Loading text="加载数据源列表..." />
  if (error) return <ErrorState title="加载失败" message={error.message} onRetry={() => refetch()} />

  return (
    <div className="space-y-6">
      <PageHeader
        title="数据源"
        description="管理数据采集来源和访问策略"
        actions={
          <button
            onClick={openCreateForm}
            className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            <Plus className="h-4 w-4" />
            添加数据源
          </button>
        }
      />

      {/* Add/Edit Form Modal */}
      {showForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="w-full max-w-lg rounded-lg border border-border bg-card p-6 shadow-lg">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-medium">{editingSource ? "编辑数据源" : "添加数据源"}</h3>
              <button onClick={resetForm} className="text-muted-foreground hover:text-foreground">
                <X className="h-5 w-5" />
              </button>
            </div>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium">名称 *</label>
                <input
                  type="text"
                  value={formName}
                  onChange={(e) => setFormName(e.target.value)}
                  required
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
                  placeholder="数据源名称"
                />
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <label className="text-sm font-medium">类型 *</label>
                  <select
                    value={formType}
                    onChange={(e) => setFormType(e.target.value as SourceType)}
                    className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                  >
                    {sourceTypes.map((opt) => (
                      <option key={opt.value} value={opt.value}>{opt.label}</option>
                    ))}
                  </select>
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">访问策略</label>
                  <select
                    value={formAccessPolicy}
                    onChange={(e) => setFormAccessPolicy(e.target.value as AccessPolicy)}
                    className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
                  >
                    {accessPolicies.map((opt) => (
                      <option key={opt.value} value={opt.value}>{opt.label}</option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">URL</label>
                <input
                  type="url"
                  value={formUrl}
                  onChange={(e) => setFormUrl(e.target.value)}
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
                  placeholder="https://example.com/feed"
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">描述</label>
                <textarea
                  value={formDescription}
                  onChange={(e) => setFormDescription(e.target.value)}
                  rows={3}
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring resize-none"
                  placeholder="数据源描述"
                />
              </div>
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={resetForm}
                  className="rounded-md border border-input px-4 py-2 text-sm font-medium hover:bg-accent transition-colors"
                >
                  取消
                </button>
                <button
                  type="submit"
                  disabled={createMutation.isPending || updateMutation.isPending}
                  className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90 disabled:opacity-50"
                >
                  {(createMutation.isPending || updateMutation.isPending) && <Loader2 className="h-4 w-4 animate-spin" />}
                  {editingSource ? "保存" : "创建"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Test Result Banner */}
      {testResult && (
        <div className={`rounded-lg border p-4 flex items-start gap-3 ${
          testResult.success
            ? "border-green-200 bg-green-50 dark:border-green-900 dark:bg-green-950"
            : "border-red-200 bg-red-50 dark:border-red-900 dark:bg-red-950"
        }`}>
          {testResult.success ? (
            <CheckCircle className="h-5 w-5 text-green-600 dark:text-green-400 flex-shrink-0 mt-0.5" />
          ) : (
            <AlertCircle className="h-5 w-5 text-red-600 dark:text-red-400 flex-shrink-0 mt-0.5" />
          )}
          <div className="flex-1">
            <p className="text-sm font-medium">{testResult.success ? "测试成功" : "测试失败"}</p>
            <p className="text-xs text-muted-foreground mt-0.5">{testResult.message}</p>
          </div>
          <button onClick={() => setTestResult(null)} className="text-muted-foreground hover:text-foreground">
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {/* Source Table */}
      <div className="rounded-lg border border-border bg-card">
        {!data?.items?.length ? (
          <EmptyState
            title="暂无数据源"
            description="请添加数据源以开始采集数据"
            action={
              <button
                onClick={openCreateForm}
                className="inline-flex items-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
              >
                添加数据源
              </button>
            }
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-muted-foreground">
                  <th className="px-4 py-3 font-medium">名称</th>
                  <th className="px-4 py-3 font-medium">类型</th>
                  <th className="px-4 py-3 font-medium">获取方式</th>
                  <th className="px-4 py-3 font-medium">访问策略</th>
                  <th className="px-4 py-3 font-medium">Base URL</th>
                  <th className="px-4 py-3 font-medium">文档数</th>
                  <th className="px-4 py-3 font-medium">状态</th>
                  <th className="px-4 py-3 font-medium">操作</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((source) => (
                  <tr key={source.id} className="border-b border-border last:border-0 hover:bg-accent/50 transition-colors">
                    <td className="px-4 py-3">
                      <div>
                        <p className="font-medium">{source.name}</p>
                        {source.description && (
                          <p className="text-xs text-muted-foreground mt-0.5 max-w-[200px] truncate">{source.description}</p>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3"><SourceBadge type={source.type} /></td>
                    <td className="px-4 py-3">{retrievalMethodLabels[source.type] || source.type}</td>
                    <td className="px-4 py-3"><AccessPolicyBadge policy={source.access_policy} /></td>
                    <td className="px-4 py-3 max-w-[200px] truncate text-xs text-muted-foreground">{source.url ?? "-"}</td>
                    <td className="px-4 py-3">{source.document_count}</td>
                    <td className="px-4 py-3">
                      <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${
                        source.status === "active"
                          ? "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300"
                          : "bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-300"
                      }`}>
                        {source.status === "active" ? "启用" : "禁用"}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-1">
                        <button
                          onClick={() => openEditForm(source)}
                          className="inline-flex items-center justify-center rounded-md p-1.5 text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
                          title="编辑"
                        >
                          <Pencil className="h-4 w-4" />
                        </button>
                        <button
                          onClick={() => handleTest(source.id)}
                          disabled={testMutation.isPending}
                          className="inline-flex items-center justify-center rounded-md p-1.5 text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
                          title="测试"
                        >
                          <TestTube2 className="h-4 w-4" />
                        </button>
                        <button
                          onClick={() => handleToggleEnabled(source)}
                          className="inline-flex items-center justify-center rounded-md p-1.5 text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
                          title={source.status === "active" ? "禁用" : "启用"}
                        >
                          <Power className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Compliance Notice */}
      <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 dark:border-amber-900 dark:bg-amber-950">
        <div className="flex items-start gap-3">
          <Shield className="h-5 w-5 text-amber-600 dark:text-amber-400 flex-shrink-0 mt-0.5" />
          <p className="text-sm text-amber-800 dark:text-amber-300">
            EconEvidence 仅处理公开资料、开放获取资料和用户有权访问的材料。请勿配置绕过登录、付费墙或访问限制的采集方式。
          </p>
        </div>
      </div>
    </div>
  )
}
