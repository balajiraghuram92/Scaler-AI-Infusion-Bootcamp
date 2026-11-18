import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { BOTS } from "../config/bots";

export function HomePage() {
  const navigate = useNavigate();
  const firstReady = BOTS.find((b) => b.status === "ready");
  const [choice, setChoice] = useState(firstReady?.id ?? "");

  return (
    <main className="home">
      <h1>Which help bot do you need?</h1>
      <form
        className="home-picker"
        onSubmit={(e) => {
          e.preventDefault();
          if (choice) navigate(`/bots/${choice}`);
        }}
      >
        <select value={choice} onChange={(e) => setChoice(e.target.value)} aria-label="Help bot">
          {BOTS.map((b) => (
            <option key={b.id} value={b.id}>
              {b.name}
              {b.status === "coming-soon" ? " (coming soon)" : ""}
            </option>
          ))}
        </select>
        <button className="btn primary" type="submit">
          Open
        </button>
      </form>

      <ul className="bot-cards">
        {BOTS.map((b) => (
          <li key={b.id} className={`bot-card ${b.status}`}>
            <Link to={`/bots/${b.id}`}>
              <strong>{b.name}</strong>
              {b.status === "coming-soon" && <span className="badge subtle">Coming soon</span>}
              <span className="muted">{b.tagline}</span>
            </Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
