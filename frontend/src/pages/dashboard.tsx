import {
  Files,
  CheckCircle2,
  Clock3,
  CircleAlert,
  ArrowUpRight,
  MessagesSquare,
  ScanText,
} from "lucide-react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
} from "recharts";
import { Link, useOutletContext } from "react-router-dom";
import { useData, type User } from "../api";
import { Title, Upload, Button, Docs, Waiting } from "../ui";
export default function Dashboard() {
  const user = useOutletContext<User>();
  const { data: d, error } = useData("/analytics/dashboard", 5000);
  if (!d) return <Waiting error={error} />;
  return (
    <>
      <Title
        name={"Welcome, " + user.name.split(" ")[0]}
        hint="Here’s what’s happening in your workspace."
      >
        <Upload compact />
      </Title>
      <div className="cards">
        {(
          [
            ["Documents", d.total, Files, "violet"],
            ["Processed", d.completed, CheckCircle2, "green"],
            ["Pending", d.pending, Clock3, "orange"],
            ["Failed", d.failed, CircleAlert, "red"],
          ] as const
        ).map(([label, count, Icon, color]) => (
          <div className="panel metric" key={label}>
            <div className="row spread">
              {label}
              <span className={"format " + color}>
                <Icon />
              </span>
            </div>
            <b>{count}</b>
          </div>
        ))}
      </div>
      <div className="split">
        <section className="panel stack">
          <div className="row spread">
            <h3>Document uploads</h3>
            <small>Last 14 days · UTC</small>
          </div>
          <div style={{ height: 205 }}>
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={d.activity} margin={{ left: -25, right: 10 }}>
                <defs>
                  <linearGradient id="purple" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#8B5CF6" stopOpacity=".32" />
                    <stop offset="100%" stopColor="#8B5CF6" stopOpacity=".01" />
                  </linearGradient>
                </defs>
                <CartesianGrid
                  vertical={false}
                  stroke="var(--border)"
                  strokeDasharray="4 4"
                />
                <XAxis
                  dataKey="day"
                  tickFormatter={(s) => s.slice(5)}
                  tickLine={false}
                  axisLine={false}
                  tick={{ fontSize: 11, fill: "var(--muted)" }}
                />
                <YAxis
                  allowDecimals={false}
                  axisLine={false}
                  tickLine={false}
                  tick={{ fontSize: 11, fill: "var(--muted)" }}
                />
                <Tooltip
                  contentStyle={{
                    background: "var(--panel)",
                    borderColor: "var(--border)",
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="uploads"
                  stroke="#8b5cf6"
                  strokeWidth={3}
                  fill="url(#purple)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </section>
        <section className="panel stack">
          <h3>Workspace usage</h3>
          {[
            ["Pages processed", d.pages],
            ["AI conversations", d.conversations],
            ["Avg. processing", d.seconds + " s"],
            [
              "AI operations",
              d.usage.reduce(
                (n: number, u: { count: number }) => n + u.count,
                0,
              ),
            ],
            [
              "Reported tokens",
              d.usage.some((u: any) => u.tokens != null)
                ? d.usage.reduce((n: number, u: any) => n + u.tokens, 0)
                : "Unavailable",
            ],
          ].map(([k, v]) => (
            <div className="row spread" key={k}>
              <p>{k}</p>
              <strong>{v}</strong>
            </div>
          ))}
        </section>
      </div>
      <div className="row wrap">
        {Object.entries<number>(d.categories).map(([k, v]) => (
          <span className="tag" key={k}>
            {k} · {v}
          </span>
        ))}
      </div>
      <div className="row spread">
        <h2>Recent uploads</h2>
        <Button asChild variant="ghost">
          <Link to="/app/documents">
            View all <ArrowUpRight />
          </Link>
        </Button>
      </div>
      {d.total ? <Docs rows={d.recent} /> : <Upload />}
      <div className="row wrap">
        <Button variant="outline" asChild>
          <Link to="/app/chat">
            <MessagesSquare />
            Ask a question
          </Link>
        </Button>
        <Button variant="outline" asChild>
          <Link to="/app/extract">
            <ScanText />
            Review extracted fields
          </Link>
        </Button>
      </div>
    </>
  );
}
