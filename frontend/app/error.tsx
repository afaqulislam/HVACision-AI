"use client";

import { ButtonLink } from "@/components/ui";

export default function ErrorPage({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <div className="mx-auto flex min-h-[70vh] w-full max-w-xl flex-col items-center justify-center px-4 text-center">
      <span className="flex h-14 w-14 items-center justify-center rounded-3xl bg-danger-50 text-danger-600">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" aria-hidden="true">
          <path d="M12 3 2 20h20L12 3Z" /><path d="M12 9v5" /><path d="M12 17h.01" />
        </svg>
      </span>
      <h1 className="mt-6 text-3xl font-extrabold tracking-[-0.04em] text-ink">Something interrupted the view.</h1>
      <p className="mt-2 text-sm leading-relaxed text-muted">
        Your saved assessments are safe. Try again, or return to your workspace.
      </p>
      <div className="mt-7 flex flex-wrap justify-center gap-3">
        <button type="button" onClick={reset} className="btn-primary">Try again</button>
        <ButtonLink href="/" variant="secondary">Back to workspace</ButtonLink>
      </div>
    </div>
  );
}
