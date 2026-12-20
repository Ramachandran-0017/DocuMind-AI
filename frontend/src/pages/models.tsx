import { useData, percent } from "../api";
import { Title, Waiting } from "../ui";
export default function Models() {
  const { data: d, error } = useData("/analytics/ml-models");
  if (!d) return <Waiting error={error} />;
  return (
    <>
      <Title
        name="Model analytics"
        hint={
          d.selected.name + " · " + d.version + " · scikit-learn " + d.sklearn
        }
      />
      <section className="panel stack">
        <h3>Held-out performance</h3>
        <p>
          Synthetic English examples · {d.splits.join(" / ")} train, validation
          and test. Shared phrases make these results optimistic.
        </p>
        <div className="cards">
          {Object.entries<number>(d.test).map(([k, v]) => (
            <div key={k} className="metric">
              <small>{k.replace("_", " ")}</small>
              <b>{percent(v)}</b>
            </div>
          ))}
        </div>
      </section>
      <section className="panel stack">
        <h3>Confusion matrix</h3>
        <p>Rows show actual labels. Columns show predictions.</p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Actual</th>
                {d.labels.map((s: string) => (
                  <th key={s}>{s}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {d.confusion.map((r: number[], i: number) => (
                <tr key={i}>
                  <th>{d.labels[i]}</th>
                  {r.map((n, j) => (
                    <td
                      key={j}
                      style={{ background: "rgba(139,92,246," + n / 12 + ")" }}
                    >
                      {n}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <h3>Dataset distribution</h3>
        <div className="row wrap">
          {Object.entries<number>(d.distribution).map(([k, v]) => (
            <span className="tag" key={k}>
              {k} · {v}
            </span>
          ))}
        </div>
      </section>
      <section className="panel stack">
        <h3>Validation comparison</h3>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Classifier",
                  "α or C",
                  "Accuracy",
                  "Precision",
                  "Recall",
                  "Macro F1",
                ].map((s) => (
                  <th key={s}>{s}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {d.validation.map((r: any, i: number) => (
                <tr key={i}>
                  <td>{r.name}</td>
                  <td>{r.parameter}</td>
                  {["accuracy", "precision", "recall", "macro_f1"].map((k) => (
                    <td key={k}>{percent(r[k])}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <h3>Training history</h3>
        {d.history.map((m: any) => (
          <div className="row spread" key={m.version}>
            <span>{m.version}</span>
            <strong>Test F1 · {percent(m.test.macro_f1)}</strong>
          </div>
        ))}
      </section>
    </>
  );
}
