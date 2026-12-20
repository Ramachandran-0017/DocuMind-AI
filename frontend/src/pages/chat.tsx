import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowUp, Copy, Plus, RotateCcw, Sparkles, Trash2 } from "lucide-react";
import Markdown from "react-markdown";
import { toast } from "sonner";
import {
  useData,
  request,
  cache,
  action,
  notify,
  useProcessed,
  type Source,
} from "../api";
import { Button, Title, Waiting } from "../ui";
type Message = { id: string; role: string; text: string; sources: Source[] };
type Conversation = { id: string; title: string; selection: string[] };
export default function Chat() {
  const [params] = useSearchParams();
  const [selected, select] = useState<string[]>(params.getAll("doc")),
    [id, setId] = useState(""),
    [text, set] = useState(""),
    [live, stream] = useState(""),
    [pending, ask] = useState(""),
    [page, setPage] = useState(1);
  const { data: history, error: historyError } = useData<Conversation[]>(
    "/conversations?page=" + page,
  );
  const { data: docs } = useProcessed();
  const { data, error } = useData<{ messages: Message[] }>(
    id ? "/conversations/" + id : "",
  );
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const box = end.current?.parentElement;
    if (box) box.scrollTop = box.scrollHeight;
  }, [data, live, pending]);
  function open(c?: Conversation) {
    setId(c?.id || "");
    select(c?.selection || []);
    set("");
  }
  async function send(question: string) {
    if (pending || !question.trim()) return;
    ask(question);
    set("");
    stream("");
    try {
      const r = await request("/ai/chat/stream", "POST", {
        query: question,
        documents: selected,
        conversation_id: id || null,
      });
      const reader = r.body!.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "",
        doneId = "";
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += value;
        const frames = buffer.split("\n\n");
        buffer = frames.pop()!;
        for (const frame of frames) {
          const event = JSON.parse(frame.slice(6));
          if (event.delta) stream((old) => old + event.delta);
          if (event.done) doneId = event.done.conversation_id;
        }
      }
      if (!doneId) throw Error("Stream interrupted");
      await cache.invalidateQueries();
      setPage(1);
      setId(doneId);
    } catch (e) {
      notify(e);
      set(question);
    } finally {
      ask("");
      stream("");
    }
  }
  const msgs = data?.messages || [];
  return (
    <>
      <Title
        name="AI chat"
        hint="Ask a question and follow the evidence back to its source."
      >
        <Button onClick={() => open()} disabled={!!pending}>
          <Plus />
          New chat
        </Button>
      </Title>
      <div className="chat">
        <section className="panel stack history">
          <h3>Conversations</h3>
          {historyError && <Waiting error={historyError} />}
          {history?.map((c) => (
            <div className="row" key={c.id}>
              <button
                disabled={!!pending}
                onClick={() => open(c)}
                className={
                  "truncate flex-1 text-left " + (c.id === id ? "purple" : "")
                }
              >
                {c.title}
              </button>
              <Button
                disabled={!!pending}
                variant="ghost"
                size="icon"
                aria-label="Delete conversation"
                onClick={() => {
                  if (confirm("Delete conversation?"))
                    action(
                      "/conversations/" + c.id,
                      "DELETE",
                      undefined,
                      "Deleted",
                    )
                      .then(() => {
                        if (c.id === id) open();
                      })
                      .catch(notify);
                }}
              >
                <Trash2 />
              </Button>
            </div>
          ))}
          {!history?.length && <p>No conversations yet</p>}
          <div className="row">
            {page > 1 && (
              <button onClick={() => setPage(page - 1)}>Previous</button>
            )}
            {history?.length === 50 && (
              <button onClick={() => setPage(page + 1)}>More</button>
            )}
          </div>
        </section>
        <section className="thread panel">
          <details>
            <summary>
              {selected.length
                ? selected.length + " selected files"
                : "All processed documents"}
            </summary>
            <div className="choices">
              <button className="purple" onClick={() => select([])}>
                Clear selection
              </button>
              {docs?.items.map((d) => (
                <label key={d.id} className="row">
                  <input
                    type="checkbox"
                    checked={selected.includes(d.id)}
                    onChange={(e) =>
                      select(
                        e.target.checked
                          ? [...selected, d.id]
                          : selected.filter((x) => x !== d.id),
                      )
                    }
                  />
                  {d.name}
                </label>
              ))}
            </div>
          </details>
          <div className="messages">
            {id && !data ? (
              <Waiting error={error} />
            ) : !msgs.length && !pending ? (
              <div className="intro stack">
                <span className="spark">
                  <Sparkles />
                </span>
                <h2>What would you like to know?</h2>
                {[
                  "Summarize the key points",
                  "What are the payment terms?",
                  "When is the invoice due?",
                ].map((t) => (
                  <Button key={t} variant="outline" onClick={() => set(t)}>
                    {t}
                  </Button>
                ))}
              </div>
            ) : (
              msgs.map((m, i) => (
                <article key={m.id} className={m.role}>
                  {m.role === "user" ? (
                    m.text
                  ) : (
                    <>
                      <div className="prose">
                        <Markdown
                          components={{
                            img: () => null,
                            a: ({ children }) => <span>{children}</span>,
                          }}
                        >
                          {m.text}
                        </Markdown>
                      </div>
                      {m.sources.map((s) => (
                        <details key={s.chunk_id}>
                          <summary>
                            [{s.number}] {s.name} · p. {s.page}
                          </summary>
                          <p>{s.excerpt}</p>
                          <Link
                            className="purple"
                            to={
                              "/app/documents/" +
                              s.document_id +
                              "?page=" +
                              s.page
                            }
                          >
                            Open source →
                          </Link>
                        </details>
                      ))}
                      <div className="row">
                        <Button
                          size="icon"
                          variant="ghost"
                          aria-label="Copy answer"
                          onClick={() =>
                            navigator.clipboard
                              .writeText(m.text)
                              .then(() => toast.success("Copied"))
                              .catch(notify)
                          }
                        >
                          <Copy />
                        </Button>
                        {i === msgs.length - 1 && (
                          <Button
                            disabled={!!pending}
                            size="sm"
                            variant="ghost"
                            onClick={() => send(msgs[i - 1].text)}
                          >
                            <RotateCcw />
                            Regenerate
                          </Button>
                        )}
                      </div>
                    </>
                  )}
                </article>
              ))
            )}
            {pending && (
              <>
                <article className="user">{pending}</article>
                <article className="assistant" aria-live="polite">
                  {live || "Reading sources…"}
                </article>
              </>
            )}
            <div ref={end} />
          </div>
          <form
            className="row"
            onSubmit={(e) => {
              e.preventDefault();
              send(text);
            }}
          >
            <input
              value={text}
              onChange={(e) => set(e.target.value)}
              placeholder="Ask your documents…"
              aria-label="Ask your documents"
              maxLength={1200}
            />
            <Button
              size="icon"
              aria-label="Send"
              disabled={!text.trim() || !!pending}
            >
              <ArrowUp />
            </Button>
          </form>
        </section>
      </div>
    </>
  );
}
