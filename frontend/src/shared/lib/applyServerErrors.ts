import type { FieldValues, Path, UseFormSetError } from "react-hook-form";

type ServerError = {
  message?: string;
  fields?: Record<string, string>;
};

/**
 * Map API `error.fields` onto react-hook-form fields (nested names like `restrictions.pets`
 * work as-is) and the overall message onto `root`.
 */
export function applyServerErrors<T extends FieldValues>(
  setError: UseFormSetError<T>,
  error: ServerError,
): void {
  if (error.fields) {
    for (const [name, message] of Object.entries(error.fields)) {
      setError(name as Path<T>, { type: "server", message });
    }
  }
  if (error.message) {
    setError("root", { type: "server", message: error.message });
  }
}
