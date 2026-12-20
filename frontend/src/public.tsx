import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  ArrowUpRight,
  FileText,
  ScanText,
  Search,
  MessagesSquare,
  Sparkles,
  Layers3,
  Check,
  Quote,
  ChartColumn,
  ShieldCheck,
} from "lucide-react";
import { Logo, Button, Theme } from "./ui";
import { api, session } from "./api";
import { toast } from "sonner";
const features = [
  [
    ScanText,
    "Read scanned pages",
    "Turn scans and digital files into searchable text with page-level OCR.",
  ],
  [
    Layers3,
    "Organize automatically",
    "A trained classifier sorts invoices, résumés, contracts and five more categories.",
  ],
  [
    Search,
    "Search by meaning",
    "Combine exact terms and sentence embeddings to find relevant passages.",
  ],
  [
    MessagesSquare,
    "Ask across files",
    "Compare selected documents and open the source behind each citation.",
  ],
  [
    ChartColumn,
    "Review extracted data",
    "Correct fields and line items before exporting to CSV or JSON.",
  ],
  [
    ShieldCheck,
    "Choose where AI runs",
    "Keep inference local or configure Ollama, Gemini or OpenAI.",
  ],
] as const;
function Example() {
  const [source, setSource] = useState(false);
  return (
    <div className="example" id="example">
      <div className="orb" />
      <div className="back-sheet" />
      <article className={"sheet " + (source ? "highlight" : "")}>
        <div className="row">
          <span className="pdf format">
            <FileText />
          </span>
          <strong>Quarterly report.pdf</strong>
          <span className="ml-auto muted">p. 4</span>
        </div>
        <div className="paper">
          <small>NORTHSTAR &nbsp; / &nbsp; FINANCE</small>
          <h3>Revenue overview</h3>
          <div className="lines" />
          <div className="bars">
            {[22, 30, 24, 36, 47, 39, 58, 62, 52, 77, 73, 98].map((n, i) => (
              <i key={i} style={{ height: n + "%" }} />
            ))}
          </div>
          <mark>Revenue grew 24% year over year.</mark>
        </div>
      </article>
      <div className="question">How much did revenue grow?</div>
      <div className="answer">
        <div className="row">
          <span className="spark">
            <Sparkles />
          </span>
          <strong>DocuMind AI</strong>
          <Check className="ml-auto text-green-600" />
        </div>
        <p>
          Revenue grew <b>24% year over year</b> during the quarter.
        </p>
        <button onClick={() => setSource(!source)} aria-pressed={source}>
          <Quote /> Quarterly report.pdf · p. 4 <ArrowUpRight />
        </button>
      </div>
      <small className="caption">Interactive example · Synthetic data</small>
    </div>
  );
}
export function Landing() {
  return (
    <div className="landing">
      <header>
        <Logo />
        <nav>
          <a href="#features">Features</a>
          <a href="#workflow">How it works</a>
          <a href="#formats">Formats</a>
        </nav>
        <div className="row">
          <Theme />
          <Link className="signin" to="/login">
            Sign in
          </Link>
          <Button asChild>
            <Link to="/register">
              Get started <ArrowRight />
            </Link>
          </Button>
        </div>
      </header>
      <div className="hero-bg">
        <section className="hero">
          <div>
            <div className="eyebrow">
              <Sparkles /> AI document intelligence
            </div>
            <h1>
              Find answers in
              <br />
              <em>every document.</em>
            </h1>
            <p>
              Search your files, extract the details that matter, and ask
              questions with answers you can trace to the page.
            </p>
            <div className="row">
              <Button asChild>
                <Link to="/register">
                  Create workspace <ArrowRight />
                </Link>
              </Button>
              <Button variant="outline" asChild>
                <a href="#workflow">How it works</a>
              </Button>
            </div>
            <div className="formats" id="formats">
              {["PDF", "DOCX", "TXT", "PNG", "JPG"].map((t) => (
                <span key={t}>
                  <FileText />
                  {t}
                </span>
              ))}
            </div>
          </div>
          <Example />
        </section>
      </div>
      <section id="features" className="marketing">
        <small>CAPABILITIES</small>
        <h2>From raw files to usable data</h2>
        <div>
          {features.map(([Icon, name, desc]) => (
            <article key={name}>
              <Icon />
              <h3>{name}</h3>
              <p>{desc}</p>
            </article>
          ))}
        </div>
      </section>
      <section id="workflow" className="marketing">
        <small>HOW IT WORKS</small>
        <h2>One workspace, three steps</h2>
        <div>
          {[
            "Upload a document",
            "Review text and fields",
            "Ask, verify and export",
          ].map((t, i) => (
            <article key={t}>
              <b>0{i + 1}</b>
              <h3>{t}</h3>
              <p>
                {
                  [
                    "Drop in a report, contract, invoice or scan.",
                    "Check the predicted category and correct any extracted values.",
                    "Read cited passages in context or download structured data.",
                  ][i]
                }
              </p>
            </article>
          ))}
        </div>
        <Button asChild>
          <Link to="/register">
            Get started <ArrowRight />
          </Link>
        </Button>
      </section>
      <footer>
        <Logo />
        <Link to="/login">Sign in to your workspace →</Link>
      </footer>
    </div>
  );
}
export function Auth({ mode }: { mode: string }) {
  const nav = useNavigate(),
    [busy, setBusy] = useState(false),
    [err, setErr] = useState("");
  const reset = mode === "reset",
    forgot = mode === "forgot",
    register = mode === "register";
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setErr("");
    const values = Object.fromEntries(new FormData(e.currentTarget));
    try {
      const r = await api(
        "/auth/" +
          (reset ? "reset-password" : forgot ? "forgot-password" : mode),
        "POST",
        reset ? { ...values, token: location.hash.slice(1) } : values,
      );
      if (forgot || reset) {
        toast.success(
          reset
            ? "Password updated"
            : "Check your email for a reset link if registered",
        );
        nav("/login", { replace: true });
      } else {
        session(r.access_token);
        nav("/app", { replace: true });
      }
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="auth">
      <div className="row spread">
        <Logo />
        <Theme />
      </div>
      <form onSubmit={submit} className="panel stack">
        <div className="spark">
          <Sparkles />
        </div>
        <h1>
          {register
            ? "Create your workspace"
            : reset
              ? "Set a new password"
              : forgot
                ? "Reset your password"
                : "Welcome back"}
        </h1>
        {register && (
          <label>
            Full name
            <input name="name" autoComplete="name" required maxLength={70} />
          </label>
        )}
        {!reset && (
          <label>
            Email address
            <input
              type="email"
              autoComplete="email"
              name="email"
              required
              placeholder="you@example.com"
            />
          </label>
        )}
        {!forgot && (
          <label>
            Password
            <input
              type="password"
              autoComplete={
                mode === "login" ? "current-password" : "new-password"
              }
              name="password"
              minLength={10}
              maxLength={128}
              required
              placeholder="At least 10 characters"
            />
          </label>
        )}
        {mode === "login" && <Link to="/forgot">Forgot password?</Link>}
        {err && <p role="alert">{err}</p>}
        <Button disabled={busy}>
          {busy
            ? "Please wait…"
            : register
              ? "Create account"
              : reset
                ? "Update password"
                : forgot
                  ? "Send reset link"
                  : "Sign in"}
          <ArrowRight />
        </Button>
        <p>
          {mode === "login" ? (
            <>
              New to DocuMind? <Link to="/register">Create account</Link>
            </>
          ) : (
            <Link to="/login">Back to sign in</Link>
          )}
        </p>
      </form>
    </div>
  );
}
