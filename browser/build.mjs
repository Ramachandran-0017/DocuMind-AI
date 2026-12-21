import { build } from "esbuild";
import { copyFileSync, mkdirSync, readdirSync } from "node:fs";
mkdirSync("../workspace", { recursive: true });
for (const [src, name] of Object.entries({
  "fflate/LICENSE": "fflate-license.txt",
  "lucide/LICENSE": "lucide-license.txt",
  "tesseract.js/dist/worker.min.js.LICENSE.txt": "worker.min.js.LICENSE.txt",
  "pdfjs-dist/build/pdf.min.mjs": "pdf.js",
  "pdfjs-dist/build/pdf.worker.min.mjs": "pdf.worker.js",
  "tesseract.js/dist/worker.min.js": "worker.js",
  "tesseract.js-core/tesseract-core-lstm.wasm.js": "ocr.js",
  "@tesseract.js-data/eng/4.0.0/eng.traineddata.gz": "eng.traineddata.gz",
  "@fontsource-variable/inter/files/inter-latin-wght-normal.woff2":
    "inter.woff2",
})) {
  copyFileSync("node_modules/" + src, "../workspace/" + name);
  const pkg = src
    .split("/")
    .slice(0, src.startsWith("@") ? 2 : 1)
    .join("/");
  const license = readdirSync("node_modules/" + pkg).find((x) =>
    /^licen[sc]e/i.test(x),
  );
  if (license)
    copyFileSync(
      "node_modules/" + pkg + "/" + license,
      "../workspace/" + pkg.split("/").pop() + "-license.txt",
    );
}
await build({
  entryPoints: ["app.js"],
  external: ["./pdf.js"],
  bundle: true,
  minify: true,
  format: "esm",
  outfile: "../workspace/app.js",
  loader: { ".txt": "text" },
  legalComments: "eof",
});
