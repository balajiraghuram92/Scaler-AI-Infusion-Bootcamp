// Right-side "Past conversations" panel backed by per-(botId, userId) browser localStorage.
import type { ChatController, SavedThread } from "../hooks/useChat";
import { Icon } from "./Icon";

function formatShortTime(ts: number): string {
  const d = new Date(ts);
  const now = new Date();
  const sameDay =
    d.getFullYear() === now.getFullYear() &&
    d.getMonth() === now.getMonth() &&
    d.getDate() === now.getDate();
  return sameDay
    ? d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
    : d.toLocaleDateString([], { month: "short", day: "numeric" });
}

function visibleMessageCount(t: SavedThread): number {
  return t.messages.filter((m) => m.role === "user" || m.role === "assistant").length;
}

export function HistoryPanel({ chat }: { chat: ChatController }) {
  return (
    <aside className="history-panel" aria-label="Past conversations">
      <div className="history-header">
        <div className="history-title-row">
          <h3>Past conversations</h3>
          <span className="history-count" aria-label={`${chat.threads.length} saved conversations`}>
            {chat.threads.length}
          </span>
        </div>
        <button
          type="button"
          className="btn primary history-new-btn"
          onClick={chat.newChat}
          disabled={chat.streaming}
          title="Start a new chat"
        >
          <Icon name="chat" size={14} />
          New chat
        </button>
      </div>

      <div className="history-list">
        {chat.threads.length === 0 ? (
          <p className="history-empty">No past conversations yet. Send a message to start one.</p>
        ) : (
          chat.threads.map((t) => {
            const active = t.threadId === chat.threadId;
            const count = visibleMessageCount(t);
            return (
              <div key={t.threadId} className={`history-item${active ? " active" : ""}`}>
                <button
                  type="button"
                  className="history-item-btn"
                  onClick={() => chat.selectThread(t.threadId)}
                  disabled={chat.streaming}
                  aria-current={active ? "true" : undefined}
                >
                  <div className="history-title">{t.title}</div>
                  <div className="history-meta">
                    <span>
                      {count} {count === 1 ? "msg" : "msgs"} · {formatShortTime(t.updatedAt)}
                    </span>
                    {t.interrupt && <span className="history-badge">Action needed</span>}
                  </div>
                </button>
                <button
                  type="button"
                  className="icon-btn xs history-delete-btn"
                  onClick={() => chat.deleteThread(t.threadId)}
                  disabled={chat.streaming}
                  title="Delete conversation"
                  aria-label={`Delete conversation ${t.title}`}
                >
                  <Icon name="trash" size={14} />
                </button>
              </div>
            );
          })
        )}
      </div>

      <div className="history-footer">
        <span className="muted">Saved locally per user</span>
        {chat.threads.length > 0 && (
          <button
            type="button"
            className="link-btn"
            onClick={chat.clearHistory}
            disabled={chat.streaming}
          >
            Clear all
          </button>
        )}
      </div>
    </aside>
  );
}
