import { Button } from "@/shared/ui/Button";

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="py-12 text-center">
      <p className="text-danger">{message}</p>
      {onRetry ? (
        <Button className="mt-3" type="button" onClick={onRetry}>
          Retry
        </Button>
      ) : null}
    </div>
  );
}
