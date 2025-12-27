
import "./globals.css";
import Link from "next/link";

export const metadata = { title: "ORYND — Model Ops" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="container" style={{ paddingTop: 16 }}>
          <div className="row" style={{ justifyContent: 'space-between', marginBottom: 16 }}>
            <strong>ORYND — Model Ops (Stage 1)</strong>
            <div className="row">
              <Link href="/" className="btn">Runs</Link>
              <Link href="/structure" className="btn">Structure</Link>
              <Link href="/analytics" className="btn">Analytics</Link>
            </div>
          </div>
          {children}
        </div>
      </body>
    </html>
  );
}
