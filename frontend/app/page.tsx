import { redirect } from "next/navigation";

// De startpagina is het overzicht van zoekopdrachten (scherm 2).
export default function Home() {
  redirect("/searches");
}
