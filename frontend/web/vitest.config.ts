// vitest.config.ts
import { defineConfig } from "vitest/config";
import { fileURLToPath, URL } from "node:url";

export default defineConfig({
  // tsconfig.json は Next.js のために JSX をそのまま残すので、テストではここで変換する
  oxc: { jsx: { runtime: "automatic" } },
  test: {
    environment: "jsdom", // React コンポーネントのテストには jsdom を利用
    globals: true, // グローバル変数を利用する
    setupFiles: ["./tests/setup.ts"], // セットアップファイルを読み込む
    include: ["tests/**/*.test.{ts,tsx}", "tests/**/*.spec.{ts,tsx}"],
    server: { deps: { inline: ["next-auth"] } }, // "next/server" を拡張子なしで読むので、Node.js のままでは解決できない
  },
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./", import.meta.url)), // tsconfig.json のエイリアスに合わせる
    },
  },
});
