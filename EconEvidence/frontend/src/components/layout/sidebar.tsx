"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import {
  LayoutDashboard,
  Library,
  Upload,
  Globe,
  Search,
  Network,
  Settings,
  Scale,
  FileCheck,
  Clock,
  GitCompareArrows,
  Database,
  RefreshCw,
} from "lucide-react"
import { cn } from "@/lib/utils"

const navItems = [
  { href: "/", label: "仪表盘", icon: LayoutDashboard },
  { href: "/library", label: "文档库", icon: Library },
  { href: "/ingest", label: "数据导入", icon: Upload },
  { href: "/sources", label: "数据源", icon: Globe },
  { href: "/search", label: "搜索", icon: Search },
  { href: "/entities", label: "实体", icon: Network },
  { href: "/settings", label: "设置", icon: Settings },
]

const policyNavItems = [
  { href: "/policies", label: "政策仪表盘", icon: Scale },
  { href: "/policies/library", label: "政策库", icon: FileCheck },
  { href: "/policies/timeline", label: "时间线", icon: Clock },
  { href: "/policies/compare", label: "政策对比", icon: GitCompareArrows },
  { href: "/policy-sources", label: "政策来源", icon: Database },
  { href: "/policy-sync", label: "同步历史", icon: RefreshCw },
]

export function Sidebar() {
  const pathname = usePathname()

  return (
    <aside className="fixed left-0 top-0 z-40 h-screen w-60 border-r border-border bg-card">
      <div className="flex h-14 items-center border-b border-border px-4">
        <Link href="/" className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-md bg-primary text-primary-foreground text-sm font-bold">
            E
          </div>
          <span className="text-lg font-semibold">EconEvidence</span>
        </Link>
      </div>
      <nav className="flex flex-col gap-1 p-3">
        {navItems.map((item) => {
          const isActive =
            item.href === "/"
              ? pathname === "/"
              : pathname.startsWith(item.href)
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                isActive
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
              )}
            >
              <item.icon className="h-4 w-4" />
              {item.label}
            </Link>
          )
        })}

        <div className="mt-3 mb-1 px-3">
          <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground/70">政策智能</p>
        </div>
        {policyNavItems.map((item) => {
          const isActive = pathname.startsWith(item.href)
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                isActive
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
              )}
            >
              <item.icon className="h-4 w-4" />
              {item.label}
            </Link>
          )
        })}
      </nav>
      <div className="absolute bottom-0 left-0 right-0 border-t border-border p-4">
        <p className="text-xs text-muted-foreground">
          经济政策与商业证据研究平台
        </p>
      </div>
    </aside>
  )
}
