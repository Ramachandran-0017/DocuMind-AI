import React, { lazy, Suspense, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Navigate,
  Outlet,
  useLocation,
  Link,
} from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { LazyMotion, m, MotionConfig } from "framer-motion";
import {
  LayoutDashboard,
  Files,
  MessagesSquare,
  ScanText,
  Search,
  ChartNoAxesCombined,
  Settings,
  ShieldCheck,
  PanelLeft,
  Menu,
  LogOut,
  X,
} from "lucide-react";
import { Toaster } from "sonner";
import { api, cache, session, useData, type User, notify } from "./api";
import { Logo, Button, Waiting, Theme } from "./ui";
import { Landing, Auth } from "./public";
import "@fontsource-variable/inter";
import "./styles.css";
const Dashboard = lazy(() => import("./pages/dashboard")),
  Library = lazy(() => import("./pages/library")),
  Detail = lazy(() => import("./pages/detail")),
  Chat = lazy(() => import("./pages/chat")),
  Extract = lazy(() => import("./pages/extract")),
  SearchPage = lazy(() => import("./pages/search")),
  Models = lazy(() => import("./pages/models")),
  Account = lazy(() => import("./pages/account")),
  Admin = lazy(() => import("./pages/admin"));
const nav = [
  ["", "Overview", LayoutDashboard],
  ["documents", "Documents", Files],
  ["chat", "AI chat", MessagesSquare],
  ["extract", "Data extraction", ScanText],
  ["search", "Search", Search],
  ["models", "Model analytics", ChartNoAxesCombined],
  ["settings", "Settings", Settings],
  ["admin", "Administration", ShieldCheck],
] as const;
function Shell() {
  const { data: user, error } = useData<User>("/auth/me");
  const [mini, setMini] = useState(false),
    [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  if (!user) return <Waiting error={error} />;
  return (
    <div className={"shell " + (mini ? "mini " : "") + (open ? "open" : "")}>
      {open && (
        <button
          className="shade"
          aria-label="Close navigation"
          onClick={() => setOpen(false)}
        />
      )}
      <aside>
        <div className="row spread">
          <Logo />
          <Button
            className="mobile"
            variant="ghost"
            size="icon"
            aria-label="Close menu"
            onClick={() => setOpen(false)}
          >
            <X />
          </Button>
        </div>
        <nav>
          {nav.map(([path, name, Icon], i) =>
            path === "admin" && !user.admin ? null : (
              <React.Fragment key={name}>
                {[0, 2, 6].includes(i) && (
                  <small>
                    {i === 0
                      ? "Workspace"
                      : i === 2
                        ? "Intelligence"
                        : "Account"}
                  </small>
                )}
                <NavLink
                  title={name}
                  end={!path}
                  to={"/app" + (path ? "/" + path : "")}
                  onClick={() => setOpen(false)}
                >
                  <Icon />
                  <span>{name}</span>
                </NavLink>
              </React.Fragment>
            ),
          )}
        </nav>
        <div className="identity">
          <Link to="/app/settings" className="avatar">
            {user.name[0].toUpperCase()}
          </Link>
          <span className="min-w-0">
            <strong>{user.name}</strong>
            <small>{user.email}</small>
          </span>
          <Button
            size="icon"
            variant="ghost"
            aria-label="Log out"
            onClick={async () => {
              try {
                await api("/auth/logout", "POST");
                session("");
                location.assign("/login");
              } catch (e) {
                notify(e);
              }
            }}
          >
            <LogOut />
          </Button>
        </div>
      </aside>
      <main>
        <div className="toolbar">
          <Button
            size="icon"
            variant="ghost"
            aria-label="Toggle sidebar"
            className="desktop"
            onClick={() => setMini(!mini)}
          >
            <PanelLeft />
          </Button>
          <Button
            size="icon"
            variant="ghost"
            aria-label="Open menu"
            className="mobile"
            onClick={() => setOpen(true)}
          >
            <Menu />
          </Button>
          <span>
            Workspace <b>/</b>{" "}
            {nav.find(([p]) => p === (pathname.split("/")[2] || ""))?.[1]}
          </span>
          <Link
            className="ml-auto"
            aria-label="Search documents"
            to="/app/search"
          >
            <Search />
          </Link>
          <Theme />
        </div>
        <m.div
          key={pathname}
          initial={{ opacity: 0, y: 5 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.18 }}
          className="content"
        >
          <Suspense fallback={<Waiting />}>
            <Outlet context={user} />
          </Suspense>
        </m.div>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={cache}>
    <MotionConfig reducedMotion="user">
      <LazyMotion
        features={() => import("framer-motion").then((m) => m.domAnimation)}
      >
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<Landing />} />
            {["login", "register", "forgot", "reset"].map((p) => (
              <Route
                key={p}
                path={"/" + p}
                element={<Auth key={p} mode={p} />}
              />
            ))}
            <Route path="/app" element={<Shell />}>
              <Route index element={<Dashboard />} />
              <Route path="documents" element={<Library />} />
              <Route path="documents/:id" element={<Detail />} />
              <Route path="chat" element={<Chat />} />
              <Route path="extract" element={<Extract />} />
              <Route path="search" element={<SearchPage />} />
              <Route path="models" element={<Models />} />
              <Route path="settings" element={<Account />} />
              <Route path="admin" element={<Admin />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </LazyMotion>
    </MotionConfig>
    <Toaster richColors position="bottom-right" />
  </QueryClientProvider>,
);
