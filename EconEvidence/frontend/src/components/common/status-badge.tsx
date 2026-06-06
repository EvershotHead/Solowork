import { cn, getStatusColor } from "@/lib/utils"

interface StatusBadgeProps {
  status: string
  className?: string
}

const statusLabels: Record<string, string> = {
  completed: "已完成",
  success: "成功",
  parsed: "已解析",
  failed: "失败",
  pending: "待处理",
  running: "运行中",
  processing: "处理中",
}

export function StatusBadge({ status, className }: StatusBadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium",
        getStatusColor(status),
        className
      )}
    >
      {statusLabels[status] || status}
    </span>
  )
}
