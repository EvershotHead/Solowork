import { cn } from "@/lib/utils"
import type { AccessPolicy } from "@/types"

interface AccessPolicyBadgeProps {
  policy: AccessPolicy
  className?: string
}

const accessPolicyConfig: Record<AccessPolicy, { label: string; color: string }> = {
  public: { label: "公开", color: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300" },
  private: { label: "私有", color: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300" },
  restricted: { label: "受限", color: "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300" },
}

export function AccessPolicyBadge({ policy, className }: AccessPolicyBadgeProps) {
  const config = accessPolicyConfig[policy] || { label: policy, color: "bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-300" }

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
