export function PhotoGallery({ media }: { media: { url: string; caption?: string }[] }) {
  if (!media.length) return <div className="text-sm text-muted">No photos</div>;
  return (
    <div className="grid grid-cols-2 gap-2 md:grid-cols-3">
      {media.map((m) => (
        <img key={m.url} src={m.url} alt={m.caption ?? ""} className="h-32 w-full object-cover" />
      ))}
    </div>
  );
}
