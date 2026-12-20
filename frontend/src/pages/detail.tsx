import { useState, useEffect } from "react";
import {
  Link,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import {
  Download,
  Trash2,
  Pencil,
  MessagesSquare,
  RefreshCw,
  ScanText,
} from "lucide-react";
import {
  useData,
  action,
  notify,
  request,
  download,
  bytes,
  date,
} from "../api";
import { Title, Button, Docs, Status, Waiting } from "../ui";
function Preview({
  url,
  ext,
  page,
}: {
  url: string;
  ext: string;
  page: number;
}) {
  const [src, set] = useState("");
  useEffect(() => {
    let blob = "";
    const controller = new AbortController();
    request(url + "/download", "GET", undefined, controller.signal)
      .then((r) => r.blob())
      .then((b) => {
        if (!controller.signal.aborted) {
          blob = URL.createObjectURL(b);
          set(blob);
        }
      })
      .catch((e) => {
        if (!controller.signal.aborted) notify(e);
      });
    return () => {
      controller.abort();
      URL.revokeObjectURL(blob);
    };
  }, [url]);
  return src ? (
    ext === ".pdf" ? (
      <iframe title="Document preview" src={src + "#page=" + page} />
    ) : (
      <img alt="Document preview" src={src} />
    )
  ) : (
    <Waiting />
  );
}
export default function Detail() {
  const { id } = useParams(),
    nav = useNavigate(),
    [params] = useSearchParams();
  const path = "/documents/" + id;
  const { data: d, error } = useData(path, 3500);
  const { data: pages, error: pageError } = useData(
    d?.status === "Completed" ? path + "/text" : "",
  );
  const [tab, setTab] = useState(params.has("page") ? "Text" : "Preview");
  const [page, setPage] = useState(Number(params.get("page")) || 1);
  if (!d) return <Waiting error={error} />;
  const done = d.status === "Completed";
  return (
    <>
      <Link className="purple" to="/app/documents">
        ← Documents
      </Link>
      <Title
        name={d.name}
        hint={
          bytes(d.size) +
          " · " +
          date(d.created_at) +
          " · " +
          d.pages +
          " pages"
        }
      >
        <div className="row">
          <Button
            size="icon"
            variant="outline"
            aria-label="Rename"
            onClick={() => {
              const name = prompt("Document name", d.name);
              if (name) action(path, "PATCH", { name }).catch(notify);
            }}
          >
            <Pencil />
          </Button>
          <Button
            size="icon"
            variant="outline"
            aria-label="Download original"
            onClick={() => download(path + "/download", d.name).catch(notify)}
          >
            <Download />
          </Button>
          <Button
            size="icon"
            variant="destructive"
            aria-label="Delete file"
            onClick={() => {
              if (confirm("Permanently delete this file and its index?"))
                action(path, "DELETE", undefined, "Deleted")
                  .then(() => nav("/app/documents"))
                  .catch(notify);
            }}
          >
            <Trash2 />
          </Button>
        </div>
      </Title>
      <div className="row wrap">
        <Status value={d.status} />
        {d.status === "Failed" && (
          <>
            <p role="alert">{d.error}</p>
            <Button
              onClick={() =>
                action(path + "/reprocess", "POST", undefined, "Queued").catch(
                  notify,
                )
              }
            >
              <RefreshCw />
              Retry
            </Button>
          </>
        )}
        {done && (
          <>
            <Button asChild>
              <Link to={"/app/chat?doc=" + id}>
                <MessagesSquare />
                Ask AI
              </Link>
            </Button>
            <Button variant="outline" asChild>
              <Link to={"/app/extract?doc=" + id}>
                <ScanText />
                Edit & export
              </Link>
            </Button>
          </>
        )}
      </div>
      <div className="split">
        <section className="panel stack">
          <div className="row wrap">
            {["Preview", "Text", "Fields"].map((t) => (
              <Button
                variant={tab === t ? "soft" : "ghost"}
                key={t}
                onClick={() => setTab(t)}
              >
                {t}
              </Button>
            ))}
            {done && (
              <select
                aria-label="Select page"
                value={page}
                onChange={(e) => setPage(+e.target.value)}
              >
                {pages?.map((p: any) => (
                  <option key={p.id} value={p.number}>
                    Page {p.number}
                    {p.ocr ? " · OCR" : ""}
                  </option>
                ))}
              </select>
            )}
          </div>
          {tab === "Preview" && ![".txt", ".docx"].includes(d.ext) ? (
            <Preview url={path} ext={d.ext} page={page} />
          ) : !done ? (
            <p>Text becomes available after processing.</p>
          ) : tab === "Fields" ? (
            <pre>{JSON.stringify(d.fields, null, 2)}</pre>
          ) : pages ? (
            <pre className="paper-text">
              {pages[page - 1]?.text || "Empty page"}
            </pre>
          ) : (
            <Waiting error={pageError} />
          )}
        </section>
        <div className="stack">
          <div className="panel stack">
            <h3>Classification</h3>
            <strong className="purple">{d.category || "Pending"}</strong>
            <p>Model margin · {d.score?.toFixed(3) ?? "—"}</p>
            <small>Difference between the top two scores.</small>
          </div>
          {done && (
            <section className="panel stack">
              <h3>Summary</h3>
              {d.summary ? (
                <p>{d.summary}</p>
              ) : (
                <Button
                  onClick={() =>
                    action("/ai/summarize", "POST", { document_id: id }).catch(
                      notify,
                    )
                  }
                >
                  Summarize
                </Button>
              )}
            </section>
          )}
          <section className="panel stack">
            <h3>Processing history</h3>
            {d.history.map((h: any) => (
              <div key={h.id} className="row spread">
                <Status value={h.status} />
                <small>{h.created_at.slice(11, 19)} UTC</small>
              </div>
            ))}
            <small>Processing time · {d.seconds?.toFixed(2) ?? "—"} s</small>
          </section>
        </div>
      </div>
      {d.related.length > 0 && (
        <>
          <h2>Same category</h2>
          <Docs rows={d.related} />
        </>
      )}
    </>
  );
}
