import { useState, useDeferredValue } from "react";
import { LayoutGrid, List } from "lucide-react";
import { useData } from "../api";
import { Title, Upload, Docs, Categories, Button, Pager, Waiting } from "../ui";
export default function Library() {
  const [grid, setGrid] = useState(false),
    [page, setPage] = useState(1),
    [q, set] = useState(""),
    [status, setStatus] = useState(""),
    [category, setCategory] = useState(""),
    [sort, setSort] = useState("recent");
  const query = useDeferredValue(q);
  const { data, error } = useData(
    "/documents?" +
      new URLSearchParams({
        page: String(page),
        q: query,
        status,
        category,
        sort,
      }),
    3000,
  );
  return (
    <>
      <Title
        name="Documents"
        hint="Organize your files and track processing."
      />
      <Upload />
      <div className="row wrap filters" onChange={() => setPage(1)}>
        <input
          type="search"
          aria-label="Search files"
          placeholder="Search filenames…"
          value={q}
          onChange={(e) => set(e.target.value)}
        />
        <Categories value={category} set={setCategory} />
        <select
          aria-label="Status"
          value={status}
          onChange={(e) => setStatus(e.target.value)}
        >
          <option value="">All statuses</option>
          {["Uploaded", "Queued", "Processing", "Completed", "Failed"].map(
            (t) => (
              <option key={t}>{t}</option>
            ),
          )}
        </select>
        <select
          aria-label="Sort"
          value={sort}
          onChange={(e) => setSort(e.target.value)}
        >
          <option value="recent">Newest</option>
          <option value="oldest">Oldest</option>
          <option value="name">Name</option>
          <option value="size">Size</option>
        </select>
        <Button
          variant={grid ? "outline" : "soft"}
          size="icon"
          aria-label="List view"
          onClick={() => setGrid(false)}
        >
          <List />
        </Button>
        <Button
          variant={grid ? "soft" : "outline"}
          size="icon"
          aria-label="Grid view"
          onClick={() => setGrid(true)}
        >
          <LayoutGrid />
        </Button>
      </div>
      {!data ? (
        <Waiting error={error} />
      ) : (
        <>
          <Docs rows={data.items} grid={grid} />
          <Pager page={page} set={setPage} more={page * 12 < data.total} />
        </>
      )}
    </>
  );
}
