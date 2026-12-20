import {
  Moon,
  Sun,
  FolderOpen,
  CloudUpload,
  FileText,
  Image,
  File,
  RefreshCw,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
import { useRef, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { Button } from "./components/button";
import {
  date,
  bytes,
  type DocumentRow,
  api,
  notify,
  cache,
  categories,
} from "./api";
export { Button };
export function Logo() {
  return (
    <Link className="logo" to="/">
      <img width="35" height="35" src="/mark.svg" alt="" />
      <span>
        DocuMind <b>AI</b>
      </span>
    </Link>
  );
}
export function Theme() {
  const [dark, set] = useState(
    document.documentElement.classList.contains("dark"),
  );
  return (
    <Button
      variant="ghost"
      size="icon"
      aria-label="Toggle theme"
      onClick={() => {
        localStorage.theme = dark ? "light" : "dark";
        document.documentElement.classList.toggle("dark");
        set(!dark);
      }}
    >
      {dark ? <Sun /> : <Moon />}
    </Button>
  );
}
export function Title({
  name,
  hint,
  children,
}: {
  name: string;
  hint: string;
  children?: ReactNode;
}) {
  return (
    <header className="page-title">
      <div>
        <h1>{name}</h1>
        <p>{hint}</p>
      </div>
      {children}
    </header>
  );
}
export function Status({ value }: { value: string }) {
  return <span className={"status " + value}>{value}</span>;
}
export function Empty({
  title,
  children,
}: {
  title: string;
  children?: ReactNode;
}) {
  return (
    <section className="empty panel">
      <FolderOpen />
      <h3>{title}</h3>
      {children}
    </section>
  );
}
export function Waiting({ error }: { error?: Error | null }) {
  return error ? (
    <section className="empty panel" role="alert">
      {error.message}
      <Button variant="outline" onClick={() => cache.invalidateQueries()}>
        <RefreshCw /> Retry
      </Button>
    </section>
  ) : (
    <div className="skeleton" aria-label="Loading" />
  );
}
export function Format({ ext }: { ext: string }) {
  const I =
    ext === ".pdf"
      ? FileText
      : [".jpg", ".jpeg", ".png"].includes(ext)
        ? Image
        : File;
  return (
    <span className={"format " + ext.slice(1)}>
      <I />
    </span>
  );
}
export function Docs({
  rows,
  grid = false,
}: {
  rows: DocumentRow[];
  grid?: boolean;
}) {
  return rows.length ? (
    <div className={grid ? "doc-grid" : "panel rows"}>
      {rows.map((d) => (
        <Link
          key={d.id}
          to={"/app/documents/" + d.id}
          className={"doc " + (grid ? "panel" : "")}
        >
          <Format ext={d.ext} />
          <div className="min-w-0">
            <strong title={d.name}>{d.name}</strong>
            <small>
              {bytes(d.size)} · {date(d.created_at)}
            </small>
          </div>
          <span className="category">{d.category || "Unclassified"}</span>
          <Status value={d.status} />
          <ChevronRight className="chevron" />
        </Link>
      ))}
    </div>
  ) : (
    <Empty title="No documents here yet">
      <p>Upload a file or change your filters.</p>
    </Empty>
  );
}
export function Upload({ compact = false }: { compact?: boolean }) {
  const input = useRef<HTMLInputElement>(null);
  const [progress, set] = useState("");
  const [drag, setDrag] = useState(false);
  async function upload(files: FileList | null) {
    if (!files?.length || progress) return;
    const list = Array.from(files);
    for (const [i, file] of list.entries()) {
      set("Uploading " + (i + 1) + " of " + list.length);
      const data = new FormData();
      data.append("file", file);
      try {
        await api("/documents/upload", "POST", data);
        toast.success(file.name + " queued");
      } catch (e) {
        notify(e);
      }
    }
    set("");
    if (input.current) input.current.value = "";
    await cache.invalidateQueries();
  }
  return (
    <>
      <input
        hidden
        multiple
        ref={input}
        aria-label={compact ? "Upload documents" : "Choose documents"}
        type="file"
        accept=".pdf,.docx,.txt,.png,.jpg,.jpeg"
        onChange={(e) => upload(e.target.files)}
      />
      {compact ? (
        <Button disabled={!!progress} onClick={() => input.current?.click()}>
          <CloudUpload />
          {progress || "Upload files"}
        </Button>
      ) : (
        <button
          className={"drop " + (drag ? "active" : "")}
          onDragOver={(e) => {
            e.preventDefault();
            setDrag(true);
          }}
          onDragLeave={() => setDrag(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDrag(false);
            upload(e.dataTransfer.files);
          }}
          disabled={!!progress}
          onClick={() => input.current?.click()}
        >
          <CloudUpload />
          <span>
            <strong>{progress || "Drop documents here or browse files"}</strong>
            <small>PDF, DOCX, TXT, PNG or JPG</small>
          </span>
        </button>
      )}
    </>
  );
}
export function Categories({
  value,
  set,
}: {
  value: string;
  set: (s: string) => void;
}) {
  return (
    <select
      aria-label="Category"
      value={value}
      onChange={(e) => set(e.target.value)}
    >
      <option value="">All categories</option>
      {categories.map((c) => (
        <option key={c}>{c}</option>
      ))}
    </select>
  );
}
export function Pager({
  page,
  set,
  more,
}: {
  page: number;
  set: (n: number) => void;
  more: boolean;
}) {
  return (
    <div className="row justify-end">
      <Button
        variant="outline"
        size="icon"
        aria-label="Previous page"
        disabled={page <= 1}
        onClick={() => set(page - 1)}
      >
        <ChevronLeft />
      </Button>
      Page {page}
      <Button
        variant="outline"
        size="icon"
        aria-label="Next page"
        disabled={!more}
        onClick={() => set(page + 1)}
      >
        <ChevronRight />
      </Button>
    </div>
  );
}
