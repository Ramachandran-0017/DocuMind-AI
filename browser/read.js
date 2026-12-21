import { unzipSync } from "fflate";
import { createWorker } from "tesseract.js";
let worker;
async function scan(image) {
  worker ??= createWorker("eng", 1, {
    workerPath: new URL("./worker.js", import.meta.url).href,
    corePath: new URL("./ocr.js", import.meta.url).href,
    langPath: new URL("./", import.meta.url).href,
  });
  try {
    return (await (await worker).recognize(image)).data.text;
  } catch (e) {
    worker = null;
    throw e;
  }
}
export async function read(file, progress) {
  const type = file.name.split(".").pop().toLowerCase();
  if (file.size > 15 * 1024 * 1024) throw Error("File exceeds 15 MB.");
  if (type === "txt") return [await file.text()];
  if (["png", "jpg", "jpeg"].includes(type)) {
    progress("Reading image with English OCR…");
    return [await scan(file)];
  }
  if (type === "docx") {
    const name = "word/document.xml";
    const data = unzipSync(new Uint8Array(await file.arrayBuffer()), {
      filter: (e) => e.name === name && e.originalSize < 20000000,
    })[name];
    if (!data) throw Error("Unable to read this Word file.");
    const xml = new DOMParser().parseFromString(
      new TextDecoder().decode(data),
      "application/xml",
    );
    return [
      Array.from(xml.getElementsByTagNameNS("*", "p"), (p) =>
        Array.from(
          p.getElementsByTagNameNS("*", "t"),
          (t) => t.textContent,
        ).join(""),
      ).join("\n"),
    ];
  }
  if (type !== "pdf") throw Error("Unsupported file type.");
  const pdf = await import("./pdf.js");
  pdf.GlobalWorkerOptions.workerSrc = new URL(
    "./pdf.worker.js",
    import.meta.url,
  ).href;
  const task = pdf.getDocument({
    data: new Uint8Array(await file.arrayBuffer()),
    isEvalSupported: false,
  });
  try {
    const doc = await task.promise;
    if (doc.numPages > 80)
      throw Error("Please choose a PDF with 80 pages or fewer.");
    const pages = [];
    for (let i = 1; i <= doc.numPages; i++) {
      progress("Reading page " + i + " of " + doc.numPages + "…");
      const page = await doc.getPage(i);
      const items = (await page.getTextContent()).items;
      let text = items
        .map((t) => (t.str || "") + (t.hasEOL ? "\n" : " "))
        .join("");
      if (!text.trim()) {
        progress("Scanning page " + i + " with English OCR…");
        const canvas = document.createElement("canvas");
        const { width, height } = page.getViewport({ scale: 1 });
        const viewport = page.getViewport({
          scale: Math.min(2, 2400 / Math.max(width, height)),
        });
        canvas.width = viewport.width;
        canvas.height = viewport.height;
        await page.render({ canvas, viewport }).promise;
        text = await scan(canvas);
      }
      pages.push(text);
      page.cleanup();
    }
    return pages;
  } finally {
    await task.destroy();
  }
}
