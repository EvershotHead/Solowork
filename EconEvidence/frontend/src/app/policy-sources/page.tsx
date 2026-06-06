"use client"

import { useState } from "react"
import Link from "next/link"
import { Database, Play, TestTube, AlertTriangle, CheckCircle, Loader2 } from "lucide-react"
import { PageHeader } from "@/components/common/page-header"
import { Loading } from "@/components/common/loading"
import { ErrorState } from "@/components/common/error-state"
import { EmptyState } from "@/components/common/empty-state"
import { usePolicyAdapters, useTestPolicyAdapter, usePolicySourceSync } from "@/hooks/use-api"
import type { AdapterInfo } from "@/types"

export default function PolicySourcesPage() {
  const { data: adapters, isLoading, error, refetch } = usePolicyAdapters()
  const testAdapterMutation = useTestPolicyAdapter()
  const syncMutation = usePolicySourceSync()
  const [testResults, setTestResults] = useState<Record<string, any>>({})

  const handleTest = (name: string) => {
    testAdapterMutation.mutate(name, {
      onSuccess: (data) => {
        setTestResults((prev) => ({ ...prev, [name]: data }))
      },
    })
  }

  const handleSync = (sourceId: string) => {
    syncMutation.mutate({ sourceId, data: {} })
  }

  if (isLoading) return <Loading text="加载政策来源适配器..." />
  if (error) return <ErrorState title="加载失败" message={error.message} onRetry={() => refetch()} />

  return (
    <div className="space-y-6">
      <PageHeader
        title="政策来源"
        description="管理政策数据采集适配器"
        actions={
          <Link
            href="/policies"
            className="inline-flex items-center gap-2 rounded-md border border-input px-4 py-2 text-sm font-medium hover:bg-accent transition-colors"
          >
            返回仪表盘
          </Link>
        }
      />

      {/* Compliance Notice */}
      <div className="rounded-lg border border-yellow-200 bg-yellow-50 p-4 dark:border-yellow-800 dark:bg-yellow-950">
        <div className="flex items-start gap-3">
          <AlertTriangle className="h-5 w-5 text-yellow-600 dark:text-yellow-400 flex-shrink-0 mt-0.5" />
          <div className="space-y-1">
            <h3 className="text-sm font-medium text-yellow-800 dark:text-yellow-300">合规提示</h3>
            <p className="text-xs text-yellow-700 dark:text-yellow-400">
              政策数据采集需遵守相关法律法规，包括但不限于《数据安全法》、《个人信息保护法》等。
              请确保采集行为符合目标网站的robots.txt协议和服务条款，不得采集涉及国家秘密或个人隐私的内容。
            </p>
          </div>
        </div>
      </div>

      {/* Adapter List */}
      <div className="rounded-lg border border-border bg-card">
        <div className="border-b border-border px-6 py-4">
          <h3 className="text-sm font-medium">适配器列表</h3>
        </div>
        {!adapters || adapters.length === 0 ? (
          <EmptyState title="暂无适配器" description="未检测到可用的政策数据适配器" />
        ) : (
          <div className="divide-y divide-border">
            {adapters.map((adapter: AdapterInfo) => (
              <div key={adapter.adapter_name} className="px-6 py-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div className="rounded-md bg-blue-100 dark:bg-blue-900 p-2">
                      <Database className="h-5 w-5 text-blue-600 dark:text-blue-300" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <h4 className="text-sm font-medium">{adapter.display_name}</h4>
                        <span className="text-xs text-muted-foreground">v{adapter.version}</span>
                        {adapter.enabled ? (
                          <span className="inline-flex items-center rounded-full bg-green-100 px-2 py-0.5 text-xs font-medium text-green-800 dark:bg-green-900 dark:text-green-300">
                            已启用
                          </span>
                        ) : (
                          <span className="inline-flex items-center rounded-full bg-gray-100 px-2 py-0.5 text-xs font-medium text-gray-800 dark:bg-gray-900 dark:text-gray-300">
                            已禁用
                          </span>
                        )}
                      </div>
                      <div className="flex items-center gap-3 mt-1 text-xs text-muted-foreground">
                        <span>名称: {adapter.adapter_name}</span>
                        {adapter.supports_incremental_sync && <span>支持增量同步</span>}
                        {adapter.supports_attachments && <span>支持附件</span>}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleTest(adapter.adapter_name)}
                      disabled={testAdapterMutation.isPending}
                      className="inline-flex items-center gap-1.5 rounded-md border border-input px-3 py-1.5 text-xs font-medium hover:bg-accent disabled:opacity-50 transition-colors"
                    >
                      <TestTube className="h-3.5 w-3.5" />
                      测试连接
                    </button>
                    <button
                      onClick={() => handleSync(adapter.adapter_name)}
                      disabled={syncMutation.isPending || !adapter.enabled}
                      className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                    >
                      {syncMutation.isPending ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <Play className="h-3.5 w-3.5" />
                      )}
                      同步
                    </button>
                  </div>
                </div>

                {/* Test Result */}
                {testResults[adapter.adapter_name] && (
                  <div className={`mt-3 rounded-md p-3 text-xs ${
                    testResults[adapter.adapter_name].success
                      ? "bg-green-50 border border-green-200 dark:bg-green-950 dark:border-green-800"
                      : "bg-red-50 border border-red-200 dark:bg-red-950 dark:border-red-800"
                  }`}>
                    <div className="flex items-center gap-2">
                      {testResults[adapter.adapter_name].success ? (
                        <CheckCircle className="h-4 w-4 text-green-600 dark:text-green-400" />
                      ) : (
                        <AlertTriangle className="h-4 w-4 text-red-600 dark:text-red-400" />
                      )}
                      <span className="font-medium">
                        {testResults[adapter.adapter_name].success ? "连接成功" : "连接失败"}
                      </span>
                    </div>
                    {testResults[adapter.adapter_name].message && (
                      <p className="mt-1 text-muted-foreground">{testResults[adapter.adapter_name].message}</p>
                    )}
                    {testResults[adapter.adapter_name].document_count != null && (
                      <p className="mt-1">可获取文档数: {testResults[adapter.adapter_name].document_count}</p>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
