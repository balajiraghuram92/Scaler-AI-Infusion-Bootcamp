import { Link, useMatch, useNavigate } from "react-router-dom";
import { usingMock } from "../api";
import { BOTS } from "../config/bots";
import { useUser } from "../UserContext";

export function Header() {
  // The header sits in the layout route, so read the bot id from the URL directly.
  const botId = useMatch("/bots/:botId")?.params.botId;
  const navigate = useNavigate();
  const { users, userId, setUserId } = useUser();

  return (
    <header className="header">
      <Link to="/" className="brand">
        Help Bots
      </Link>
      {usingMock && (
        <span className="badge" title="VITE_USE_MOCK=true: replies are canned, no backend is called">
          Mock API
        </span>
      )}
      <div className="header-controls">
        <label className="inline-field">
          <span>Bot</span>
          <select value={botId ?? ""} onChange={(e) => e.target.value && navigate(`/bots/${e.target.value}`)}>
            <option value="" disabled>
              Choose…
            </option>
            {BOTS.map((b) => (
              <option key={b.id} value={b.id}>
                {b.name}
                {b.status === "coming-soon" ? " (soon)" : ""}
              </option>
            ))}
          </select>
        </label>
        <label className="inline-field">
          <span>User</span>
          <select value={userId ?? ""} onChange={(e) => setUserId(e.target.value)} disabled={users.length === 0}>
            {users.length === 0 && <option value="">No users</option>}
            {users.map((u) => (
              <option key={u.user_id} value={u.user_id}>
                {u.display_name}
              </option>
            ))}
          </select>
        </label>
      </div>
    </header>
  );
}
