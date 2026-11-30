// Left "setup" card: bot, user, display option, capabilities, sample prompts, and opt-in Admin Ops.
// Model choice will slot in here later, next to the bot picker.

import { useState, type ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { BOTS, type BotConfig } from "../config/bots";
import type { ChatController } from "../hooks/useChat";
import { usePrefs } from "../hooks/usePrefs";
import { useUser } from "../UserContext";
import { AdminOpsPanel } from "./AdminOpsPanel";
import { Icon } from "./Icon";

interface Props {
  bot: BotConfig;
  chat: ChatController;
  onOpenSession: () => void;
}

export function SetupPanel({ bot, chat, onOpenSession }: Props) {
  const navigate = useNavigate();
  const { users, userId, setUserId } = useUser();
  const [prefs, setPrefs] = usePrefs();
  const busy = chat.streaming || !!chat.interrupt;

  return (
    <aside className="setup-panel" aria-label="Setup">
      <div className="setup-section">
        <label className="setup-label" htmlFor="bot-select">
          Bot
        </label>
        <div className="select-row">
          <select id="bot-select" value={bot.id} onChange={(e) => navigate(`/bots/${e.target.value}`)}>
            {BOTS.map((b) => (
              <option key={b.id} value={b.id} disabled={b.status === "coming-soon"}>
                {b.name}
                {b.status === "coming-soon" ? " (coming soon)" : ""}
              </option>
            ))}
          </select>
          <button className="square-btn" onClick={onOpenSession} title="Session details" aria-label="Session details">
            <Icon name="sliders" size={18} />
          </button>
        </div>

        <label className="setup-label" htmlFor="user-select">
          User
        </label>
        <select
          id="user-select"
          value={userId ?? ""}
          onChange={(e) => setUserId(e.target.value)}
          disabled={users.length === 0}
        >
          {users.length === 0 && <option value="">No users</option>}
          {users.map((u) => (
            <option key={u.user_id} value={u.user_id}>
              {u.display_name}
            </option>
          ))}
        </select>
        <p className="section-description">Switching user starts a new conversation.</p>
      </div>

      <hr />

      <div className="setup-section">
        <h2 className="setup-label">Agent steps</h2>
        <p className="section-description">Show graph nodes and tool calls in the conversation.</p>
        <Switch label="Show agent steps" checked={prefs.showSteps} onChange={(v) => setPrefs({ showSteps: v })} />
      </div>

      <hr />

      {bot.capabilities && bot.capabilities.length > 0 && (
        <Collapsible title="Capabilities">
          <p className="section-description">What this bot can do today, and what is planned.</p>
          <ul className="cap-list">
            {bot.capabilities.map((c) => (
              <li key={c.name}>
                <div>
                  <div>{c.name}</div>
                  <div className="cap-detail">{c.detail}</div>
                </div>
                <span className={`cap-status ${c.status}`}>{c.status === "live" ? "Live" : "Planned"}</span>
              </li>
            ))}
          </ul>
        </Collapsible>
      )}

      {bot.suggestions.length > 0 && (
        <Collapsible title="Sample prompts">
          <div className="prompt-list">
            {bot.suggestions.map((s) => (
              <button key={s} className="pill-btn" disabled={!userId || busy} onClick={() => chat.send(s)}>
                {s}
              </button>
            ))}
          </div>
        </Collapsible>
      )}

      {bot.adminOps?.supportsIngest && (
        <Collapsible title="Admin Ops">
          <AdminOpsPanel key={bot.id} botId={bot.id} />
        </Collapsible>
      )}
    </aside>
  );
}

export function Switch({
  label,
  checked,
  onChange,
  hideLabel,
}: {
  label: string;
  checked: boolean;
  onChange: (v: boolean) => void;
  hideLabel?: boolean;
}) {
  return (
    <label className="switch">
      <input type="checkbox" role="switch" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <span className="switch-slider" aria-hidden />
      <span className={hideLabel ? "sr-only" : "switch-text"}>{label}</span>
    </label>
  );
}

function Collapsible({ title, defaultOpen, children }: { title: string; defaultOpen?: boolean; children: ReactNode }) {
  const [open, setOpen] = useState(!!defaultOpen);
  return (
    <div className="collapsible">
      <button className="collapsible-btn" aria-expanded={open} onClick={() => setOpen(!open)}>
        <span aria-hidden>{open ? "▼" : "▶"}</span> {title}
      </button>
      {open && <div className="collapsible-content">{children}</div>}
    </div>
  );
}
