"use client";

import { Suspense } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Paragraph, SecondaryActionButton } from "@rijkshuisstijl-community/components-react";
import { isApiError } from "@/api/client";
import { logout } from "@/api/endpoints";
import { useUserStore } from "./user-store";

/** Link naar beheer die eruitziet als knop (net als "Uitloggen"): het gaat naar een andere pagina. */
function AdminLink({ current = false }: { current?: boolean }) {
  return (
    <Link
      href="/admin"
      className="utrecht-button-link utrecht-button-link--html-a utrecht-button-link--secondary-action"
      aria-current={current ? "page" : undefined}
    >
      Beheer
    </Link>
  );
}

/**
 * Dezelfde link, met `aria-current="page"` als je op /admin bent. Leest het pad met usePathname(): op een pagina als
 * /searches/[id] is dat pas bekend als de pagina draait (cacheComponents), dus dit staat in een eigen <Suspense>.
 * Alleen dit stukje wacht dan; de rest van de kop wordt gewoon vooraf gemaakt.
 */
function AdminLinkForCurrentPage() {
  const pathname = usePathname();
  return <AdminLink current={pathname === "/admin"} />;
}

/** Wie er is ingelogd + uitloggen (en voor een beheerder: naar beheer). Staat in de kop van elke pagina; leeg als niemand is ingelogd. */
export function UserMenu() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const user = useUserStore((state) => state.user);
  const clearUser = useUserStore((state) => state.clearUser);

  function finishLogout() {
    clearUser();
    // Alle opgehaalde gegevens (zoekopdrachten, kandidaten) weg uit het geheugen.
    queryClient.clear();
    router.replace("/login");
  }

  const logoutMutation = useMutation({
    mutationFn: logout,
    onSuccess: finishLogout,
    // 401: de sessie was al verlopen, dus de gebruiker is al uitgelogd.
    onError: (error) => {
      if (isApiError(error) && error.status === 401) finishLogout();
    },
  });

  if (!user) return null;

  return (
    <div className="user-menu">
      {/* Fallback: dezelfde link zonder aria-current, zodat de kop niet verspringt. */}
      {user.role === "admin" && (
        <Suspense fallback={<AdminLink />}>
          <AdminLinkForCurrentPage />
        </Suspense>
      )}
      <Paragraph>Ingelogd als {user.email}</Paragraph>
      <SecondaryActionButton type="button" onClick={() => logoutMutation.mutate()} disabled={logoutMutation.isPending}>
        Uitloggen
      </SecondaryActionButton>
      {logoutMutation.isError && (
        <Paragraph role="alert">Uitloggen is niet gelukt. Probeer het opnieuw.</Paragraph>
      )}
    </div>
  );
}
