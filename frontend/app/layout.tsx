import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "OpenRestore Studio",
  description: "Phục hồi vùng ảnh và nâng độ phân giải hoàn toàn trên hạ tầng của bạn.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="vi">
      <body>{children}</body>
    </html>
  );
}

