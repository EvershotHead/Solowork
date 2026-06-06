import { cn } from "@/lib/utils"
import type { SourceType } from "@/types"

interface SourceBadgeProps {
  type: SourceType
  className?: string
}

const sourceTypeConfig: Record<SourceType, { label: string; color: string }> = {
  rss: { label: "RSS", color: "bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-300" },
  web: { label: "网页", color: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300" },
  api: { label: "API", color: "bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-300" },
  file: { label: "文件", color: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300" },
  manual: { label: "手动", color: "bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-300" },
}

export function SourceBadge({ type, className }: SourceBadgeProps) {
  const config = sourceTypeConfig[type] || { label: type, color: "bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-300" }

  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium",
        config.color,
        className
      )}
    >
      {config.label}
    </span>
  )
}
