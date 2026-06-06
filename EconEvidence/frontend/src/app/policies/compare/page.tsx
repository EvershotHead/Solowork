"use client"

import { useState } from "react"
import Link from "next/link"
import { GitCompareArrows, Search, ArrowRight, ArrowLeftRight } from "lucide-react"
import { PageHeader } from "@/components/common/page-header"
import { Loading } from "@/components/common/loading"
import { ErrorState } from "@/components/common/error-state"
import { EmptyState } from "@/components/common/empty-state"
import { usePolicies, usePolicyCompare } from "@/hooks/use-api"
import { formatDate, truncate } from "@/lib/utils"

const legalLevelLabels: Record<string, string> = {
  law: "法律", administrative_regulation: "行政法规", departmental_rule: "部门规章",
  normative_document: "规范性文件", local_regulation: "地方性法规",
  judicial_interpretation: "司法解释", other: "其他",
}

export default function PolicyComparePage() {
  const [policyAId, setPolicyAId] = useState("")
  const [policyBId, setPolicyBId] = useState("")
  const [searchA, setSearchA] = useState("")
  const [searchB, setSearchB] = useState("")
  const [compareResult, setCompareResult] = useState<any>(null)

  const { data: policiesA } = usePolicies(searchA ? { search: searchA, page_size: "20" } : undefined)
  const { data: policiesB } = usePolicies(searchB ? { search: searchB, page_size: "20" } : undefined)
  const compareMutation = usePolicyCompare()

  const handleCompare = () => {
    if (!policyAId || !policyBId) return
    compareMutation.mutate(
      { policy_id_a: policyAId, policy_id_b: policyBId },
      { onSuccess: (data) => setCompareResult(data) }
    )
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="政策对比"
        description="选择两个政策进行对比分析"
        actions={
          <Link
            href="/policies"
            className="inline-flex items-center gap-2 rounded-md border border-input px-4 py-2 text-sm font-medium hover:bg-accent transition-colors"
          >
            返回仪表盘
          </Link>
        }
      />

      {/* Policy Selectors */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Policy A */}
        <div className="rounded-lg border border-border bg-card p-4 space-y-4">
          <h3 className="text-sm font-medium">政策 A</h3>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <input
              type="text"
              placeholder="搜索政策..."
              value={searchA}
              onChange={(e) => setSearchA(e.target.value)}
              className="w-full rounded-md border border-input bg-background pl-9 pr-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
          <select
            value={policyAId}
            onChange={(e) => setPolicyAId(e.target.value)}
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          >
            <option value="">选择政策 A</option>
            {policiesA?.items?.map((p) => (
              <option key={p.policy_id} value={p.policy_id}>
                {truncate(p.policy_title, 50)}
              </option>
            ))}
          </select>
          {policyAId && (
            <div className="rounded-md bg-muted/50 p-3 text-xs text-muted-foreground">
              已选择: {policiesA?.items?.find((p) => p.policy_id === policyAId)?.policy_title || policyAId}
            </div>
          )}
        </div>

        {/* Policy B */}
        <div className="rounded-lg border border-border bg-card p-4 space-y-4">
          <h3 className="text-sm font-medium">政策 B</h3>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <input
              type="text"
              placeholder="搜索政策..."
              value={searchB}
              onChange={(e) => setSearchB(e.target.value)}
              className="w-full rounded-md border border-input bg-background pl-9 pr-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
          <select
            value={policyBId}
            onChange={(e) => setPolicyBId(e.target.value)}
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          >
            <option value="">选择政策 B</option>
            {policiesB?.items?.map((p) => (
              <option key={p.policy_id} value={p.policy_id}>
                {truncate(p.policy_title, 50)}
              </option>
            ))}
          </select>
          {policyBId && (
            <div className="rounded-md bg-muted/50 p-3 text-xs text-muted-foreground">
              已选择: {policiesB?.items?.find((p) => p.policy_id === policyBId)?.policy_title || policyBId}
            </div>
          )}
        </div>
      </div>

      {/* Compare Button */}
      <div className="flex justify-center">
        <button
          onClick={handleCompare}
          disabled={!policyAId || !policyBId || compareMutation.isPending}
          className="inline-flex items-center gap-2 rounded-md bg-primary px-6 py-2.5 text-sm font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {compareMutation.isPending ? (
            <Loading className="h-4 w-4" text="" />
          ) : (
            <GitCompareArrows className="h-4 w-4" />
          )}
          开始对比
        </button>
      </div>

      {/* Compare Result */}
      {compareMutation.isError && (
        <ErrorState title="对比失败" message={compareMutation.error.message} />
      )}

      {compareResult && (
        <div className="space-y-6">
          {/* Metadata Comparison */}
          <div className="rounded-lg border border-border bg-card">
            <div className="border-b border-border px-6 py-4">
              <h3 className="text-sm font-medium">元数据对比</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-muted-foreground">
                    <th className="px-6 py-3 font-medium w-1/4">字段</th>
                    <th className="px-6 py-3 font-medium w-[37.5%]">政策 A</th>
                    <th className="px-6 py-3 font-medium w-[37.5%]">政策 B</th>
                  </tr>
                </thead>
                <tbody>
                  {compareResult.metadata_diff?.map((diff: any, idx: number) => (
                    <tr key={idx} className="border-b border-border last:border-0">
                      <td className="px-6 py-3 font-medium text-muted-foreground">{diff.field_label || diff.field}</td>
                      <td className={`px-6 py-3 ${diff.changed ? "bg-yellow-50 dark:bg-yellow-950" : ""}`}>
                        {diff.value_a ?? "-"}
                      </td>
                      <td className={`px-6 py-3 ${diff.changed ? "bg-yellow-50 dark:bg-yellow-950" : ""}`}>
                        {diff.value_b ?? "-"}
                      </td>
                    </tr>
                  )) ?? (
                    <tr>
                      <td colSpan={3} className="px-6 py-8 text-center text-muted-foreground">
                        暂无元数据对比结果
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Classification Changes */}
          {compareResult.classification_diff && (
            <div className="rounded-lg border border-border bg-card">
              <div className="border-b border-border px-6 py-4">
                <h3 className="text-sm font-medium">分类变化</h3>
              </div>
              <div className="p-6 space-y-4">
                {compareResult.classification_diff.added?.length > 0 && (
                  <div className="space-y-2">
                    <p className="text-xs font-medium text-green-600">新增分类</p>
                    <div className="flex flex-wrap gap-2">
                      {compareResult.classification_diff.added.map((cls: any, idx: number) => (
                        <span key={idx} className="inline-flex items-center rounded-md bg-green-100 px-2.5 py-0.5 text-xs text-green-800 dark:bg-green-900 dark:text-green-300">
                          + {cls.classification_label || cls.classification_code}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
                {compareResult.classification_diff.removed?.length > 0 && (
                  <div className="space-y-2">
                    <p className="text-xs font-medium text-red-600">移除分类</p>
                    <div className="flex flex-wrap gap-2">
                      {compareResult.classification_diff.removed.map((cls: any, idx: number) => (
                        <span key={idx} className="inline-flex items-center rounded-md bg-red-100 px-2.5 py-0.5 text-xs text-red-800 dark:bg-red-900 dark:text-red-300">
                          - {cls.classification_label || cls.classification_code}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
                {compareResult.classification_diff.modified?.length > 0 && (
                  <div className="space-y-2">
                    <p className="text-xs font-medium text-yellow-600">修改分类</p>
                    <div className="flex flex-wrap gap-2">
                      {compareResult.classification_diff.modified.map((cls: any, idx: number) => (
                        <span key={idx} className="inline-flex items-center rounded-md bg-yellow-100 px-2.5 py-0.5 text-xs text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300">
                          ~ {cls.classification_label || cls.classification_code}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
                {!compareResult.classification_diff.added?.length &&
                  !compareResult.classification_diff.removed?.length &&
                  !compareResult.classification_diff.modified?.length && (
                  <p className="text-sm text-muted-foreground">两个政策的分类无差异</p>
                )}
              </div>
            </div>
          )}

          {/* Content Sections Diff */}
          {compareResult.section_diff && (
            <div className="rounded-lg border border-border bg-card">
              <div className="border-b border-border px-6 py-4">
                <h3 className="text-sm font-medium">内容变化</h3>
              </div>
              <div className="p-6 space-y-4">
                {compareResult.section_diff.added?.length > 0 && (
                  <div className="space-y-2">
                    <p className="text-xs font-medium text-green-600">新增章节</p>
                    {compareResult.section_diff.added.map((section: any, idx: number) => (
                      <div key={idx} className="rounded-md border border-green-200 bg-green-50 p-3 text-sm dark:border-green-800 dark:bg-green-950">
                        <p className="font-medium">{section.title}</p>
                        {section.content && <p className="mt-1 text-xs text-muted-foreground">{truncate(section.content, 200)}</p>}
                      </div>
                    ))}
                  </div>
                )}
                {compareResult.section_diff.removed?.length > 0 && (
                  <div className="space-y-2">
                    <p className="text-xs font-medium text-red-600">移除章节</p>
                    {compareResult.section_diff.removed.map((section: any, idx: number) => (
                      <div key={idx} className="rounded-md border border-red-200 bg-red-50 p-3 text-sm dark:border-red-800 dark:bg-red-950">
                        <p className="font-medium">{section.title}</p>
                        {section.content && <p className="mt-1 text-xs text-muted-foreground">{truncate(section.content, 200)}</p>}
                      </div>
                    ))}
                  </div>
                )}
                {compareResult.section_diff.modified?.length > 0 && (
                  <div className="space-y-2">
                    <p className="text-xs font-medium text-yellow-600">修改章节</p>
                    {compareResult.section_diff.modified.map((section: any, idx: number) => (
                      <div key={idx} className="rounded-md border border-yellow-200 bg-yellow-50 p-3 text-sm dark:border-yellow-800 dark:bg-yellow-950">
                        <p className="font-medium">{section.title}</p>
                        <p className="mt-1 text-xs text-muted-foreground">内容有变更</p>
                      </div>
                    ))}
                  </div>
                )}
                {!compareResult.section_diff.added?.length &&
                  !compareResult.section_diff.removed?.length &&
                  !compareResult.section_diff.modified?.length && (
                  <p className="text-sm text-muted-foreground">两个政策的内容无差异</p>
                )}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
