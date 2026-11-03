import { AuthGuard } from "@/auth/AuthGuard";

// Alle schermen onder /searches alleen na inloggen.
export default function SearchesLayout({ children }: LayoutProps<"/searches">) {
  return <AuthGuard>{children}</AuthGuard>;
}
