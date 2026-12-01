export function EmptyState({ title, description }: { title: string; description?: string }) {
  return (
    <div className="py-12 text-center text-muted">
      <p className="font-medium text-foreground">{title}</p>
      {description ? <p className="mt-1 text-sm">{description}</p> : null}
    </div>
  );
}
