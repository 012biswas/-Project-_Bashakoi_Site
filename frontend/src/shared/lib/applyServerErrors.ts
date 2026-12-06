import type { FieldValues, Path, UseFormSetError } from "react-hook-form";

type ServerError = {
  message?: string;
  fields?: Record<string, string>;
};

/** Map API `error.fields` onto react-hook-form, and the message onto `root`. */
export function applyServerErrors<T extends FieldValues>(
  setError: UseFormSetError<T>,
  error: ServerError,
): void {
  if (error.fields) {
    for (const [name, message] of Object.entries(error.fields)) {
      setError(name as Path<T>, { message });
    }
  }
  if (error.message) {
    setError("root", { message: error.message });
  }
}
