import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Climate Tech Carbon & Supply-Chain ESG Telemetry",
  description:
    "Real-time Scope 1, 2, and 3 supply-chain carbon accounting, supplier hotspot ranking, and green-finance readiness dashboard.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>
        <a href="#main-dashboard" className="skip-link">
          Skip to telemetry dashboard
        </a>
        {children}
      </body>
    </html>
  );
}
