import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Download, Plus, Trash2 } from "lucide-react";
import {
  useData,
  useProcessed,
  download,
  action,
  notify,
  type DocumentRow,
} from "../api";
import { Title, Button, Empty, Waiting } from "../ui";
type Item = Record<string, string | null>;
type Values = Record<string, string | null | Item[]>;
const item = {
  description: null,
  quantity: null,
  unit_price: null,
  amount: null,
};
export function Editor({ initial, id }: { initial: Values; id: string }) {
  const [fields, set] = useState(initial),
    [dirty, change] = useState(false);
  function update(k: string, v: string | null | Item[]) {
    change(true);
    set({ ...fields, [k]: v });
  }
  const items = Array.isArray(fields.line_items) ? fields.line_items : [];
  return (
    <form
      className="panel stack"
      onSubmit={(e) => {
        e.preventDefault();
        action("/ai/extract", "PATCH", { document_id: id, values: fields })
          .then((v) => {
            set(v);
            change(false);
          })
          .catch(notify);
      }}
    >
      <div className="field-grid">
        {Object.entries(fields)
          .filter(([k]) => k !== "line_items")
          .map(([k, v]) => (
            <label className="capitalize" key={k}>
              {k.replaceAll("_", " ")}
              <textarea
                rows={String(v).length > 70 ? 4 : 1}
                value={String(v ?? "")}
                placeholder="Not found"
                onChange={(e) => update(k, e.target.value || null)}
              />
            </label>
          ))}
      </div>
      {"line_items" in fields && (
        <>
          <div className="row spread">
            <h3>Line items</h3>
            <Button
              type="button"
              variant="outline"
              onClick={() => update("line_items", [...items, item])}
            >
              <Plus />
              Add item
            </Button>
          </div>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  {Object.keys(item).map((k) => (
                    <th key={k}>{k.replace("_", " ")}</th>
                  ))}
                  <th>Remove</th>
                </tr>
              </thead>
              <tbody>
                {items.map((row, i) => (
                  <tr key={i}>
                    {Object.keys(item).map((k) => (
                      <td key={k}>
                        <input
                          aria-label={k + " " + (i + 1)}
                          value={row[k] ?? ""}
                          onChange={(e) =>
                            update(
                              "line_items",
                              items.map((x, j) =>
                                j === i
                                  ? { ...row, [k]: e.target.value || null }
                                  : x,
                              ),
                            )
                          }
                        />
                      </td>
                    ))}
                    <td>
                      <Button
                        type="button"
                        size="icon"
                        variant="ghost"
                        aria-label="Remove item"
                        onClick={() =>
                          update(
                            "line_items",
                            items.length === 1
                              ? null
                              : items.filter((_, j) => i !== j),
                          )
                        }
                      >
                        <Trash2 />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      <div className="row wrap">
        <Button disabled={!dirty}>Save changes</Button>
        {["csv", "json"].map((t) => (
          <Button
            type="button"
            variant="outline"
            key={t}
            disabled={dirty}
            onClick={() =>
              download(
                "/documents/" + id + "/export/" + t,
                "fields." + t,
              ).catch(notify)
            }
          >
            <Download />
            {t.toUpperCase()}
          </Button>
        ))}
      </div>
      <small>
        Empty fields are saved as null. Use YYYY-MM-DD for dates. Save edits
        before exporting.
      </small>
    </form>
  );
}
export default function Extract() {
  const [params, set] = useSearchParams();
  const { data, error } = useProcessed();
  const id = params.get("doc") || data?.items[0]?.id;
  const doc = useData(id ? "/documents/" + id : "");
  return (
    <>
      <Title
        name="Data extraction"
        hint="Check the source, correct values, and export structured records."
      />
      {!data ? (
        <Waiting error={error} />
      ) : !id ? (
        <Empty title="Process a document to begin" />
      ) : (
        <>
          <select
            aria-label="Select document"
            value={id}
            onChange={(e) => set({ doc: e.target.value })}
          >
            {data.items.map((d: DocumentRow) => (
              <option key={d.id} value={d.id}>
                {d.name} · {d.category}
              </option>
            ))}
          </select>
          {doc.data?.fields ? (
            <Editor key={id} id={id} initial={doc.data.fields} />
          ) : (
            <Waiting error={doc.error} />
          )}
        </>
      )}
    </>
  );
}
