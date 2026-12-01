/** Map API error.fields onto react-hook-form — I1 */
export function applyServerErrors(
  _form: { setError: (name: string, error: { message: string }) => void },
  _error: { fields?: Record<string, string> },
): void {
  // no-op stub
}
