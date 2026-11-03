import "@testing-library/jest-dom/vitest";
import { afterAll, afterEach, beforeAll } from "vitest";
import { server } from "./mocks/server";
import { resetMockState } from "./mocks/handlers";
import { useUserStore } from "./auth/user-store";

// Nep-backend (MSW) voor alle tests. Een request zonder handler laat de test falen,
// zodat we nooit per ongeluk een echte server aanroepen.
beforeAll(() => server.listen({ onUnhandledFrame: "error" }));
afterEach(() => {
  server.resetHandlers();
  resetMockState();
  useUserStore.getState().clearUser();
});
afterAll(() => server.close());
