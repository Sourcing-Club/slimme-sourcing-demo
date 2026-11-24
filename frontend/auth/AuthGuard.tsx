"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { isApiError, toErrorMessageProps } from "@/api/client";
import { getCurrentUser } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import { useUserStore } from "./user-store";

// Toont de pagina alleen aan een ingelogde gebruiker; anders door naar /login.
// Dit is gemak voor de gebruiker. De echte beveiliging is de backend: die geeft 401 zonder geldige sessie.
export function AuthGuard({ children }: { children: ReactNode }) {
  const router = useRouter();
  const user = useUserStore((state) => state.user);
  const setUser = useUserStore((state) => state.setUser);

  // Na herladen is de store leeg. Dan vragen we de backend wie bij de sessiecookie hoort.
  const session = useQuery({
    queryKey: queryKeys.currentUser,
    queryFn: ({ signal }) => getCurrentUser(signal),
    enabled: user === null,
  });
  const notLoggedIn = isApiError(session.error) && session.error.status === 401;

  useEffect(() => {
    if (session.data) setUser(session.data);
  }, [session.data, setUser]);

  useEffect(() => {
    if (notLoggedIn) router.replace("/login");
  }, [notLoggedIn, router]);

  if (user) return children;
  if (session.isError && !notLoggedIn) {
    return <ErrorMessage {...toErrorMessageProps(session.error, "Controleren of je bent ingelogd is mislukt")} />;
  }
  // `auth-check`: zolang dit er staat, houdt de kop plek vrij voor het gebruikersmenu (SiteHeader, globals.css).
  return (
    <div className="auth-check">
      <LoadingStatus text="Even controleren of je bent ingelogd…" />
    </div>
  );
}
