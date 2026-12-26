import NextAuth from "next-auth";
import { authConfig } from "./auth.config";

export default NextAuth(authConfig).auth;

// Optionally, don't invoke Middleware on some paths
export const config = {
  /*
   * Match all routes except for the following:
   * - api/* (API routes)
   * - _next/static/* (static files)
   * - _next/image/* (image optimization files)
   * - assets/* (static files)
   * - assets/bgm/* (static files)
   * - assets/city_game_tileset/* (static files)
   * - images/* (static files)
   * - fonts/* (static files)
   * - favicon.ico
   * - robots.txt
   */
  matcher: [
    "/((?!api|_next/static|_next/image|assets|assets/bgm|assets/city_game_tileset|images|fonts|favicon.ico|robots.txt).*)",
  ],
};
