import type { Metadata } from "next";
import "./globals.css";
import AuthProvider from "@/components/layout/AuthProvider";

export const metadata: Metadata = {
  title: "Smart Storage AI",
  description: "Enterprise Knowledge Platform",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="bg-background text-foreground antialiased">
        {/* AuthProvider handles initialization of auth state */}
        <AuthProvider>
          {children}
        </AuthProvider>
      </body>
    </html>
  );
}