import type { NextAuthConfig } from "next-auth";
import { canOpenPage } from "./lib/domain/page-access";

export const authConfig = {
  debug: true,
  pages: {
    signIn: "/",
    signOut: "/",
    error: "/status", // TODO: 状態ページを作成する (メンテナンス中含む)
    newUser: "/",
  },
  providers: [
    // added later in auth.ts since it requires bcrypt which is only compatible with Node.js
    // while this file is also used in non-Node.js environments (e.g. Edge Runtime)
  ],
  callbacks: {
    authorized: ({ auth, request }) => canOpenPage(request.nextUrl.pathname, auth?.user != null),
  },
} satisfies NextAuthConfig;
