import type { db } from "@/db";
import type { Locale } from "@/i18n";
import type { Role } from "./authz";

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message);
  }
}

export type Tx = Parameters<Parameters<typeof db.transaction>[0]>[0];

export type Ctx = {
  tenantId: string;
  user: { id: string; name: string; role: Role; locale: Locale };
  locale: Locale;
  traceId: string;
};
