import { copyFile, mkdir } from "node:fs/promises";
import { build } from "esbuild";

const output = new URL("../src/windows_tweaks/web/", import.meta.url);

await mkdir(output, { recursive: true });
await build({
  entryPoints: ["src/app.js"],
  bundle: true,
  format: "esm",
  minifyIdentifiers: true,
  minifySyntax: true,
  outfile: new URL("app.js", output).pathname,
});
await copyFile(
  new URL("index.html", import.meta.url),
  new URL("index.html", output),
);
