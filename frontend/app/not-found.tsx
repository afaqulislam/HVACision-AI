import { ButtonLink } from "@/components/ui";

export default function NotFound() {
  return (
    <div className="mx-auto flex min-h-[70vh] w-full max-w-xl flex-col items-center justify-center px-4 text-center">
      <span className="font-mono text-6xl font-extrabold tracking-[-0.06em] text-brand-100">404</span>
      <h1 className="mt-4 text-3xl font-extrabold tracking-[-0.04em] text-ink">That page is not in this project.</h1>
      <p className="mt-2 text-sm leading-relaxed text-muted">
        The link may be old, or the project may have been deleted from your account.
      </p>
      <ButtonLink href="/" className="mt-7" iconRight="arrowRight">Return to workspace</ButtonLink>
    </div>
  );
}
