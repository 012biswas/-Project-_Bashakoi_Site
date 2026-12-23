export function PhotoGallery({ media, alt }: { media: string[]; alt: string }) {
  if (!media.length) return null;
  return (
    <div className="grid grid-cols-2 gap-2 md:grid-cols-3">
      {media.map((url) => (
        <img key={url} src={url} alt={alt} loading="lazy" className="h-40 w-full object-cover" />
      ))}
    </div>
  );
}
