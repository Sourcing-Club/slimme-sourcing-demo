import { setupServer } from "msw/node";
import { handlers } from "./handlers";

// Nep-backend in Vitest (Node). Gestart in vitest.setup.ts. Blijft ook als de backend er is (testplan #152).
export const server = setupServer(...handlers);
