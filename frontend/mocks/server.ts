import { setupServer } from "msw/node";
import { handlers } from "./handlers";

// Nep-backend in Vitest (Node). Gestart in vitest.setup.ts.
export const server = setupServer(...handlers);
