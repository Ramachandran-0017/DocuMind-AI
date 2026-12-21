import {
  createIcons,
  Layers,
  LockKeyhole,
  Moon,
  Upload,
  FolderOpen,
  CloudUpload,
  Trash2,
  Download,
  Sparkles,
  ArrowUp,
  FileText,
  ArrowUpRight,
} from "lucide";
import invoice from "../docs/samples/invoice.txt";
import agreement from "../docs/samples/agreement.txt";
import policy from "../docs/samples/policy.txt";
import { read } from "./read.js";
const $ = (id) => document.getElementById(id);
const icons = () =>
  createIcons({
    icons: {
      Layers,
      LockKeyhole,
      Moon,
      Upload,
      FolderOpen,
      CloudUpload,
      Trash2,
      Download,
      Sparkles,
      ArrowUp,
      FileText,
      ArrowUpRight,
    },
  });
const make = (tag, text, cls) => {
  const e = document.createElement(tag);
  if (text != null) e.textContent = text;
  if (cls) e.className = cls;
  return e;
};
const action = (label, handler) => {
  const b = make("button", label);
  b.onclick = handler;
  return b;
};
const icon = (name) => {
  const i = make("i");
  i.dataset.lucide = name;
  return i;
};
const docs = [];
let current,
  view = "fields",
  busy = false;
const question = document.querySelector("textarea");
function add(name, pages, sample = false) {
  const lines = pages.flatMap((page, i) =>
    page
      .split(/\r?\n|(?<=[.!?])\s+(?=[A-Z])/)
      .flatMap((s) => s.trim().match(/.{1,750}/gu) || [])
      .map((text) => ({ page: i + 1, text: text.trim() }))
      .filter((l) => l.text),
  );
  if (!lines.length) throw Error("No readable text found.");
  const data = lines.flatMap((l) => {
    const match = l.text.match(/^([^:]{1,48}):\s*(.+)$/);
    return match ? [{ label: match[1], value: match[2], page: l.page }] : [];
  });
  const text = lines.map((l) => l.text).join(" ");
  const kind = /invoice/i.test(text)
    ? "Invoice"
    : /agreement|contract/i.test(text)
      ? "Contract"
      : /handbook|policy/i.test(text)
        ? "Policy"
        : /resume|education|work experience/i.test(text)
          ? "Résumé"
          : "Document";
  const doc = { name, lines, sample, data, kind, pages: pages.length };
  docs.push(doc);
  return doc;
}
function restore() {
  for (const [name, text] of Object.entries({ invoice, agreement, policy }))
    if (!docs.some((d) => d.sample && d.name === name + ".txt"))
      add(name + ".txt", [text], true);
  select(current || docs[0]);
}
function select(doc) {
  current = doc;
  view = "fields";
  question.value = "";
  render();
  suggest();
}
function render(target) {
  $("count").textContent = docs.length;
  $("restore").hidden = docs.filter((d) => d.sample).length === 3;
  $("list").replaceChildren();
  for (const d of docs) {
    const b = action("", () => {
      select(d);
      if (innerWidth < 800) $("title").scrollIntoView({ block: "center" });
    });
    const label = make("div", d.name);
    label.append(
      make(
        "small",
        d.sample ? "Sample · " + d.kind : d.kind + " · " + d.pages + " pg",
      ),
    );
    b.append(icon("file-text"), label);
    b.setAttribute("aria-pressed", d === current);
    $("list").append(b);
  }
  const area = $("content");
  area.replaceChildren();
  $("title").textContent = current?.name || "Upload a document";
  $("kind").textContent = current
    ? current.kind +
      " · " +
      current.pages +
      (current.pages === 1 ? " page" : " pages")
    : "Library empty";
  for (const id of ["remove", "fields", "text", "export"])
    $(id).disabled = !current;
  for (const id of ["fields", "text"])
    $(id).setAttribute("aria-pressed", view === id);
  icons();
  if (!current) return;
  if (view === "fields") {
    const data = current.data;
    area.append(make("h3", data.length ? "Extracted fields" : "Text preview"));
    if (data.length) {
      const table = make("dl");
      for (const f of data.slice(0, 100))
        table.append(make("dt", f.label), make("dd", f.value));
      area.append(table);
      if (data.length > 100)
        area.append(
          make("p", "Showing the first 100 fields. Export for all fields."),
        );
    } else
      area.append(
        make(
          "p",
          current.lines
            .slice(0, 8)
            .map((l) => l.text)
            .join("\n")
            .slice(0, 1100),
          "preview",
        ),
      );
    area.append(
      make(
        "p",
        "Fields are detected from labeled text. Check the original before relying on the results.",
        "hint",
      ),
    );
  } else {
    let page = 0;
    for (const l of current.lines) {
      if (l.page !== page) {
        page = l.page;
        area.append(make("h3", "Page " + page));
      }
      const row = make("p", l.text, "line");
      area.append(row);
      if (l === target) {
        row.classList.add("hit");
        requestAnimationFrame(() => row.scrollIntoView({ block: "center" }));
      }
    }
  }
}
function suggest() {
  const box = $("results");
  box.replaceChildren();
  if (!current) return;
  box.append(make("h3", "Try asking"));
  const examples = current.data
    .slice(0, 3)
    .map((f) => "What is the " + f.label.toLowerCase() + "?");
  if (current.sample && current.kind === "Invoice")
    examples.splice(
      0,
      3,
      "What is the total amount?",
      "When is payment due?",
      "Who is the vendor?",
    );
  if (!examples.length)
    examples.push(...current.lines.slice(0, 3).map((l) => l.text.slice(0, 65)));
  for (const q of examples) {
    const b = action(q, () => {
      question.value = q;
      ask();
    });
    b.append(icon("arrow-up-right"));
    box.append(b);
  }
  icons();
}
const stop = new Set(
  "a an the of is in my this what who where when how many much are do does have for on to can you tell me about show please and document file".split(
    " ",
  ),
);
const terms = (s) => [
  ...new Set(
    (s.toLowerCase().match(/[\p{L}\p{M}\d]+/gu) || [])
      .filter((w) => !stop.has(w))
      .map(
        (w) =>
          ({
            pay: "due",
            paid: "due",
            expires: "expiration",
            expiry: "expiration",
            supplier: "vendor",
            cost: "total",
            sum: "total",
            vacation: "leave",
          })[w] || w,
      ),
  ),
];
function ask() {
  const keys = terms(question.value);
  const scope = $("scope").value === "one" ? [current].filter(Boolean) : docs;
  const matches = [];
  for (const doc of scope)
    for (const line of doc.lines) {
      const words = terms(line.text);
      const score = keys.reduce((n, k) => n + (words.includes(k) ? 1 : 0), 0);
      if (score) matches.push({ doc, line, score });
    }
  matches.sort((a, b) => b.score - a.score);
  const box = $("results");
  box.replaceChildren(
    make("h3", matches.length ? "Matching passages" : "No matching passage"),
  );
  if (!matches.length)
    box.append(make("p", "Try a name, number or phrase from the document."));
  for (const { doc, line } of matches.slice(0, 5)) {
    const b = action("", () => {
      current = doc;
      view = "text";
      render(line);
    });
    b.className = "source";
    b.append(
      make("span", line.text),
      make("small", doc.name + " · Page " + line.page + " ↗"),
    );
    box.append(b);
  }
}
document.querySelector("form").onsubmit = (e) => {
  e.preventDefault();
  ask();
};
question.onkeydown = (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    ask();
  }
};
$("scope").onchange = () => (question.value ? ask() : suggest());
$("remove").onclick = () => {
  docs.splice(docs.indexOf(current), 1);
  select(docs[0]);
};
$("restore").onclick = restore;
for (const id of ["text", "fields"])
  $(id).onclick = () => {
    view = id;
    render();
  };
$("export").onclick = () => {
  const a = make("a");
  a.download = current.name + ".json";
  a.href = URL.createObjectURL(
    new Blob(
      [
        JSON.stringify(
          {
            file: current.name,
            type: current.kind,
            fields: current.data,
            passages: current.lines,
          },
          null,
          2,
        ),
      ],
      { type: "application/json" },
    ),
  );
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
};
async function upload(files) {
  if (busy) return;
  busy = true;
  $("drop").disabled = $("upload").disabled = true;
  const errors = [];
  let last;
  const progress = (s) => ($("status").textContent = s);
  for (const f of files) {
    try {
      progress("Reading " + f.name + "…");
      const pages = await read(f, progress);
      if (pages.join("").length > 1000000)
        throw Error("Please select a smaller document.");
      last = add(f.name, pages);
    } catch (e) {
      errors.push(f.name + ": " + e.message);
    }
  }
  if (last) {
    $("scope").value = "one";
    select(last);
    if (innerWidth < 800) $("title").scrollIntoView({ block: "center" });
  }
  progress(errors.join(" "));
  $("files").value = "";
  busy = false;
  $("drop").disabled = $("upload").disabled = false;
}
$("drop").onclick = $("upload").onclick = () => $("files").click();
$("files").onchange = (e) => upload([...e.target.files]);
window.ondragover = (e) => e.preventDefault();
window.ondrop = (e) => {
  e.preventDefault();
  upload([...e.dataTransfer.files]);
};
$("theme").onclick = () => {
  localStorage.dmTheme = document.body.classList.toggle("dark")
    ? "dark"
    : "light";
};
document.body.classList.toggle("dark", localStorage.dmTheme === "dark");
restore();
