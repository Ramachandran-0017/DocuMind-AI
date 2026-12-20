import { useState } from "react";
import { useOutletContext } from "react-router-dom";
import { useData, action, notify, type User, date } from "../api";
import { Title, Button, Waiting, Pager } from "../ui";
export default function Admin() {
  const user = useOutletContext<User>(),
    [page, set] = useState(1);
  const { data: d, error } = useData("/admin?page=" + page, 10000);
  if (!d) return <Waiting error={error} />;
  return (
    <>
      <Title
        name="Administration"
        hint={
          "Classifier " +
          d.version +
          " · " +
          d.total +
          " uploads · " +
          d.completed +
          " completed · " +
          d.failed +
          " failed · " +
          d.pending +
          " pending"
        }
      />
      <section className="panel stack">
        <h3>Services</h3>
        <div className="row wrap">
          {Object.entries(d.health).map(([k, v]) => (
            <span key={k} className="tag">
              {k} · {String(v)}
            </span>
          ))}
        </div>
        <h3>AI usage</h3>
        {d.usage.map((r: any) => (
          <p key={r.action}>
            {r.action} · {r.count} calls · {r.tokens ?? "Unknown"} tokens
          </p>
        ))}
      </section>
      <section className="panel stack">
        <h3>Users</h3>
        {d.users.map((u: User & { active: boolean }) => (
          <div key={u.id} className="row wrap">
            <strong className="mr-auto">{u.email}</strong>
            {u.id !== user.id &&
              (["active", "admin"] as const).map((k) => (
                <Button
                  key={k}
                  size="sm"
                  variant="outline"
                  onClick={() => {
                    if (confirm("Change permissions for " + u.email + "?"))
                      action("/admin/users/" + u.id, "PATCH", {
                        admin: u.admin,
                        active: u.active,
                        [k]: !u[k],
                      }).catch(notify);
                  }}
                >
                  {k === "active"
                    ? u.active
                      ? "Suspend"
                      : "Enable"
                    : u.admin
                      ? "Remove admin"
                      : "Make admin"}
                </Button>
              ))}
          </div>
        ))}
        <Pager page={page} set={set} more={d.users.length === 50} />
      </section>
      <section className="panel stack">
        <h3>Failed jobs</h3>
        {d.failures.length ? (
          d.failures.map((r: any) => (
            <p key={r.id}>
              {r.doc_id} · {r.detail}
            </p>
          ))
        ) : (
          <p>No failed jobs</p>
        )}
        <h3>Audit events</h3>
        {d.logs.map((l: any) => (
          <div className="row spread" key={l.id}>
            {l.action}
            <small>{date(l.created_at)}</small>
          </div>
        ))}
      </section>
    </>
  );
}
