"use client";

export default function GlobalError({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <html lang="en">
      <body style={{ margin: 0, minHeight: "100vh", display: "grid", placeItems: "center", background: "#F6F5F1", color: "#181A1B", fontFamily: "system-ui, sans-serif" }}>
        <div style={{ maxWidth: 480, padding: 32, textAlign: "center" }}>
          <h1 style={{ fontSize: 28, letterSpacing: "-0.04em" }}>HVACision AI could not start.</h1>
          <p style={{ color: "#6F7876", lineHeight: 1.6 }}>Reload the page. If this continues, check the deployment status.</p>
          <button type="button" onClick={reset} style={{ marginTop: 24, borderRadius: 999, background: "#1F5C4E", color: "white", border: 0, padding: "12px 24px", fontWeight: 700, cursor: "pointer" }}>
            Reload
          </button>
        </div>
      </body>
    </html>
  );
}
