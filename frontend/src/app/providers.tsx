import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useEffect, type ReactNode } from "react";

import { client } from "@/api/client";
import { AuthProvider } from "@/shared/auth/AuthProvider";
import { useTheme } from "@/shared/hooks/useTheme";
import { useAuthStore } from "@/shared/stores/authStore";
import { Toast } from "@/shared/ui/Toast";
import i18n from "@/shared/i18n";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: false },
  },
});

function ThemeProvider({ children }: { children: ReactNode }) {
  const { setTheme } = useTheme();
  const user = useAuthStore((s) => s.user);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    void client.GET("/me/settings").then(({ data }) => {
      if (cancelled || !data) return;
      if (data.theme) setTheme(data.theme);
      if (data.language) void i18n.changeLanguage(data.language);
    });
    return () => {
      cancelled = true;
    };
  }, [user, setTheme]);

  return children;
}

export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <ThemeProvider>
          {children}
          <Toast />
        </ThemeProvider>
      </AuthProvider>
    </QueryClientProvider>
  );
}
