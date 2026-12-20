import { useState } from "react";
import { Link } from "react-router-dom";
import { Search } from "lucide-react";
import { api, type Source } from "../api";
import { Button, Title, Waiting, Empty, Categories } from "../ui";
import { useQuery } from "@tanstack/react-query";
export default function SearchPage() {
  const [category, set] = useState(""),
    [mode, choose] = useState("hybrid"),
    [query, run] = useState("");
  const { data, error, isFetching, refetch } = useQuery({
    queryKey: ["search", query, mode, category],
    queryFn: ({ signal }) =>
      api<Source[]>("/search/" + mode, "POST", { query, category }, signal),
    enabled: !!query,
  });
  return (
    <>
      <Title name="Search" hint="Find passages across your processed files." />
      <form
        className="panel stack"
        onSubmit={(e) => {
          e.preventDefault();
          const v = String(new FormData(e.currentTarget).get("q")).trim();
          if (query === v) refetch();
          else run(v);
        }}
      >
        <div className="row">
          <input
            name="q"
            aria-label="Question or keywords"
            placeholder="What are the payment terms?"
            required
            maxLength={1200}
          />
          <Button>
            <Search />
            Search
          </Button>
        </div>
        <div className="row wrap">
          {["hybrid", "semantic", "keyword"].map((m) => (
            <Button
              type="button"
              variant={mode === m ? "soft" : "ghost"}
              className="capitalize"
              key={m}
              onClick={() => choose(m)}
            >
              {m}
            </Button>
          ))}
          <Categories value={category} set={set} />
        </div>
      </form>
      {isFetching || error ? (
        <Waiting error={error} />
      ) : !query ? (
        <Empty title="Search by meaning or exact terms">
          <p>Hybrid ranking combines both signals.</p>
        </Empty>
      ) : !data?.length ? (
        <Empty title="No matching passages" />
      ) : (
        data.map((r, i) => (
          <Link
            to={"/app/documents/" + r.document_id + "?page=" + r.page}
            className="panel stack result"
            key={r.chunk_id}
          >
            <div className="row spread wrap">
              <strong>
                {i + 1}. {r.name} · p. {r.page}
              </strong>
              <span className="tag">Relevance {r.score.toFixed(3)}</span>
            </div>
            <p>{r.excerpt}</p>
          </Link>
        ))
      )}
    </>
  );
}
