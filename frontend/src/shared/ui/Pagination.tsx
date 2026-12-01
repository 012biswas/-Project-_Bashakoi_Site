export function Pagination({
  page,
  pageSize,
  total,
  onChange,
}: {
  page: number;
  pageSize: number;
  total: number;
  onChange?: (page: number) => void;
}) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  return (
    <div className="flex items-center gap-2 text-sm">
      <button type="button" disabled={page <= 1} onClick={() => onChange?.(page - 1)}>
        Prev
      </button>
      <span>
        {page} / {pages}
      </span>
      <button type="button" disabled={page >= pages} onClick={() => onChange?.(page + 1)}>
        Next
      </button>
    </div>
  );
}
