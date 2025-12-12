import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Distributed A2A Chatbot",
  description: "Multi-agent chatbot with Team, Food, Travel, and Analytics agents",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
