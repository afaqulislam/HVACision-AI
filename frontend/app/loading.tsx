import { Skeleton } from "@/components/ui";

export default function Loading() {
  return (
    <div className="mx-auto w-full max-w-6xl px-4 pt-28">
      <Skeleton className="h-56 rounded-5xl" />
      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[0, 1, 2, 3].map((item) => <Skeleton key={item} className="h-24 rounded-4xl" />)}
      </div>
      <div className="mt-6 grid gap-5 lg:grid-cols-2">
        <Skeleton className="h-96 rounded-4xl" />
        <Skeleton className="h-96 rounded-4xl" />
      </div>
    </div>
  );
}
