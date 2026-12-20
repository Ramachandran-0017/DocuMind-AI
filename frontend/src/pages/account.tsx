import { useOutletContext } from "react-router-dom";
import { useData, action, api, session, notify, type User } from "../api";
import { Title, Button, Theme, Waiting } from "../ui";
export default function Account() {
  const user = useOutletContext<User>();
  const { data, error } = useData("/settings");
  function exit() {
    session("");
    location.assign("/login");
  }
  return (
    <>
      <Title
        name="Settings"
        hint="Manage your profile and processing preferences."
      />
      <div className="split">
        <div className="stack">
          <form
            className="panel stack"
            onSubmit={(e) => {
              e.preventDefault();
              const data = new FormData(e.currentTarget);
              action("/auth/me", "PATCH", {
                name: data.get("name"),
                ocr: data.has("ocr"),
                summarize: data.has("summarize"),
              }).catch(notify);
            }}
          >
            <h3>Profile</h3>
            <p>{user.email}</p>
            <label>
              Full name
              <input
                required
                maxLength={70}
                name="name"
                defaultValue={user.name}
              />
            </label>
            <h3>New uploads</h3>
            <label className="row">
              <input type="checkbox" name="ocr" defaultChecked={user.ocr} />
              Read scanned pages with OCR
            </label>
            <label className="row">
              <input
                type="checkbox"
                name="summarize"
                defaultChecked={user.summarize}
              />
              Generate summaries automatically
            </label>
            <Button>Save preferences</Button>
          </form>
          <form
            className="panel stack"
            onSubmit={(e) => {
              e.preventDefault();
              api(
                "/auth/password",
                "POST",
                Object.fromEntries(new FormData(e.currentTarget)),
              )
                .then(exit)
                .catch(notify);
            }}
          >
            <h3>Change password</h3>
            <label>
              Current password
              <input
                name="current"
                required
                type="password"
                autoComplete="current-password"
              />
            </label>
            <label>
              New password
              <input
                name="password"
                required
                type="password"
                minLength={10}
                maxLength={128}
                autoComplete="new-password"
              />
            </label>
            <Button variant="outline">Update and sign out</Button>
          </form>
        </div>
        <div className="stack">
          <div className="panel row spread">
            <h3>Appearance</h3>
            <Theme />
          </div>
          <div className="panel stack">
            <h3>AI configuration</h3>
            {data ? (
              Object.entries(data).map(([k, v]) => (
                <div key={k}>
                  <small>{k.replace("_", " ")}</small>
                  <p>{String(v)}</p>
                </div>
              ))
            ) : (
              <Waiting error={error} />
            )}
          </div>
          <form
            className="panel stack"
            onSubmit={(e) => {
              e.preventDefault();
              if (
                confirm(
                  "Permanently delete your account, documents and conversations?",
                )
              )
                api(
                  "/auth/me",
                  "DELETE",
                  Object.fromEntries(new FormData(e.currentTarget)),
                )
                  .then(exit)
                  .catch(notify);
            }}
          >
            <h3>Delete account</h3>
            <label>
              Confirm password
              <input
                required
                name="password"
                type="password"
                autoComplete="current-password"
              />
            </label>
            <Button variant="destructive">Delete permanently</Button>
          </form>
        </div>
      </div>
    </>
  );
}
