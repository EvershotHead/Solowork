import type { Metadata } from "next"
import { Inter } from "next/font/google"
import "./globals.css"
import { Providers } from "./providers"
import { Sidebar } from "@/components/layout/sidebar"
import { Header } from "@/components/layout/header"

const inter = Inter({ subsets: ["latin"] })

export const metadata: Metadata = {
  title: "EconEvidence - 经济政策与商业证据研究平台",
  description: "经济政策与商业证据的智能研究平台，提供文档管理、智能搜索、实体分析等功能",
}

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode
}>) {
  return (
    <html lang="zh-CN" suppressHydrationWarning>
      <body className={inter.className}>
        <Providers>
          <div className="flex min-h-screen">
            <Sidebar />
            <div className="flex flex-1 flex-col pl-60">
              <Header />
              <main className="flex-1 p-6">{children}</main>
              <footer className="border-t border-border px-6 py-3">
                <p className="text-xs text-muted-foreground text-center">
                  EconEvidence &copy; {new Date().getFullYear()} — 本平台内容仅供研究参考，不构成投资建议。使用本平台即表示您同意相关合规要求。
                </p>
              </footer>
            </div>
          </div>
        </Providers>
      </body>
    </html>
  )
}
