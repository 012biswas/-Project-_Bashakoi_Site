/** Parse/serialise filters from location.search — I4 */
export function useUrlFilters(_keys: string[]) {
  return {
    filters: {} as Record<string, unknown>,
    setFilters: (_next: Record<string, unknown>) => undefined,
    reset: () => undefined,
  };
}
