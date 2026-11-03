import "@testing-library/jest-dom/vitest";
import { File as NodeFile } from "node:buffer";
import { afterAll, afterEach, beforeAll } from "vitest";
import { server } from "./mocks/server";
import { resetMockState } from "./mocks/handlers";
import { useUserStore } from "./auth/user-store";

// Een bestand in de tests is een File van jsdom, maar fetch komt van Node. Die twee passen niet:
// Node maakt er een leeg bestand "blob" van en het verzoek mislukt. Daarom zetten we een FormData
// vlak voor fetch om naar een FormData van Node, met de echte naam en inhoud. In de browser hoeft dit niet.
async function toNodeFormData(form: FormData): Promise<FormData> {
  // De FormData-klasse van Node is hier geen global (jsdom heeft hem vervangen); een lege Response levert er een.
  const nodeForm = await new Response("", {
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  }).formData();
  for (const [name, value] of form) {
    if (typeof value === "string") {
      nodeForm.append(name, value);
      continue;
    }
    const file = new NodeFile([new Uint8Array(await value.arrayBuffer())], value.name, { type: value.type });
    // De typen van Node en de browser verschillen iets, maar voor FormData is dit een gewoon bestand.
    // Geen bestandsnaam meegeven: dan pakt Node het bestand opnieuw in, en dat gaat hier weer mis.
    nodeForm.append(name, file as unknown as Blob);
  }
  return nodeForm;
}

function sendFormDataAsNodeFormData() {
  const mockedFetch = globalThis.fetch;
  globalThis.fetch = async (input, init) =>
    mockedFetch(input, init?.body instanceof FormData ? { ...init, body: await toNodeFormData(init.body) } : init);
}

// Nep-backend (MSW) voor alle tests. Een request zonder handler laat de test falen,
// zodat we nooit per ongeluk een echte server aanroepen.
beforeAll(() => {
  server.listen({ onUnhandledFrame: "error" });
  // Na server.listen: MSW vervangt fetch, en moet het omgezette formulier krijgen.
  sendFormDataAsNodeFormData();
});
afterEach(() => {
  server.resetHandlers();
  resetMockState();
  useUserStore.getState().clearUser();
});
afterAll(() => server.close());
