export function CompareTable({
  columns,
  rows,
}: {
  columns: { id: string; title: string; photo?: string }[];
  rows: { key: string; label: string; values: (string | number | null)[]; best_index?: number }[];
}) {
  return (
    <div className="overflow-x-auto text-sm">
      <table className="w-full">
        <thead>
          <tr>
            <th className="sticky left-0 bg-surface p-2 text-left"> </th>
            {columns.map((c) => (
              <th key={c.id} className="p-2">
                {c.title}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.key}>
              <td className="sticky left-0 bg-surface p-2">{r.label}</td>
              {r.values.map((v, i) => (
                <td
                  key={i}
                  className={r.best_index === i ? "bg-surface-alt p-2 text-primary" : "p-2"}
                >
                  {v ?? "—"}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
