import { AuthGuard } from "@/auth/AuthGuard";

// Alle schermen onder /searches (2 t/m 7) alleen na inloggen.
export default function SearchesLayout({ children }: LayoutProps<"/searches">) {
  return <AuthGuard>{children}</AuthGuard>;
}
