import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { usingMock } from "../api";
import { Composer } from "../components/Composer";
import { CopyButton } from "../components/CopyButton";
import { HistoryPanel } from "../components/HistoryPanel";
import { Icon } from "../components/Icon";
import { InterruptCard } from "../components/InterruptCard";
import { MessageList } from "../components/MessageList";
import { Modal } from "../components/Modal";
import { SetupPanel, Switch } from "../components/SetupPanel";
import { TracePanel } from "../components/TracePanel";
import { findBot, type BotConfig } from "../config/bots";
import { useChat, type ChatController } from "../hooks/useChat";
import { useHealth } from "../hooks/useHealth";
import { usePrefs } from "../hooks/usePrefs";
import { useUser } from "../UserContext";

type Dialog = "session" | "trace" | "help" | null;

export function BotPage() {
  const { botId } = useParams();
  const bot = findBot(botId);

  if (!bot || bot.status === "coming-soon") {
    return (
      <div className="container">
        <PageHeader title="Chat playground" />
        <div className="card notice-card">
          <p>{bot ? `${bot.name} is not available yet. ${bot.description}` : `No bot called “${botId}”.`}</p>
          <Link to="/">Go to Trip Buddy</Link>
        </div>
      </div>
    );
  }
  // key = bot id, so switching bots gives a fresh chat.
  return <Playground key={bot.id} bot={bot} />;
}

function PageHeader({ title }: { title: string }) {
  const [prefs, setPrefs] = usePrefs();
  return (
    <header className="page-header">
      <h1>{title}</h1>
      <div className="theme-toggle">
        <span className="toggle-icon" aria-hidden>
          <Icon name="sun" size={16} />
        </span>
        <Switch
          label="Dark mode"
          hideLabel
          checked={prefs.theme === "dark"}
          onChange={(v) => setPrefs({ theme: v ? "dark" : "light" })}
        />
        <span className="toggle-icon" aria-hidden>
          <Icon name="moon" size={16} />
        </span>
      </div>
    </header>
  );
}

function Playground({ bot }: { bot: BotConfig }) {
  const { userId, error: userError } = useUser();
  const chat = useChat(bot.id, userId);
  const [prefs] = usePrefs();
  const [dialog, setDialog] = useState<Dialog>(null);
  const close = () => setDialog(null);

  const blockedReason = !userId
    ? "Pick a user first"
    : chat.interrupt
      ? "Respond to the card above to continue"
      : undefined;
  const empty = chat.messages.length === 0 && !chat.streaming;

  return (
    <div className="container">
      <PageHeader title={`${bot.name} playground`} />

      <main className="chat-container">
        <SetupPanel bot={bot} chat={chat} onOpenSession={() => setDialog("session")} />

        <section className="chat-panel" aria-label="Chat">
          <div className="chat-header">
            <h3>Chat</h3>
            <div className="chat-controls">
              <button className="icon-btn" onClick={() => setDialog("session")} title="Session details" aria-label="Session details">
                <Icon name="sliders" size={18} />
              </button>
              <button className="icon-btn" onClick={chat.newChat} title="New chat" aria-label="New chat">
                <Icon name="chat" size={18} />
              </button>
              <button className="icon-btn" onClick={() => setDialog("trace")} title="Run trace" aria-label="Run trace">
                <Icon name="chart" size={18} />
              </button>
              <button className="icon-btn" onClick={() => setDialog("help")} title="Help" aria-label="Help">
                <Icon name="help" size={18} />
              </button>
            </div>
          </div>

          {userError && <div className="alert">Could not load users: {userError}</div>}

          {empty ? (
            <div className="chat-messages">
              <div className="welcome-message">
                <span className="chat-icon" aria-hidden>
                  <Icon name="chat" size={44} />
                </span>
                <h3>Start a conversation</h3>
                <p>{bot.tagline}. Try a sample prompt from the panel, or type below.</p>
              </div>
            </div>
          ) : (
            <MessageList
              messages={chat.messages}
              streaming={chat.streaming}
              showSteps={prefs.showSteps}
              footer={
                chat.interrupt && (
                  <InterruptCard interrupt={chat.interrupt} disabled={chat.streaming} onRespond={chat.respond} />
                )
              }
            />
          )}

          {chat.error && (
            <div className="alert" role="alert">
              <span className="alert-text">{chat.error}</span>
              <button className="link-btn" onClick={chat.dismissError}>
                Dismiss
              </button>
            </div>
          )}

          <Composer
            placeholder={`Chat with ${bot.name}...`}
            disabled={!!blockedReason || chat.streaming}
            disabledReason={blockedReason}
            streaming={chat.streaming}
            onSend={chat.send}
            onStop={chat.stop}
          />
        </section>

        <HistoryPanel chat={chat} />
      </main>

      {dialog === "session" && (
        <Modal title="Session details" onClose={close}>
          <SessionDetails bot={bot} chat={chat} />
        </Modal>
      )}
      {dialog === "trace" && (
        <Modal title="Run trace" onClose={close} wide>
          <TracePanel runs={chat.runs} />
        </Modal>
      )}
      {dialog === "help" && (
        <Modal title="How this playground works" onClose={close}>
          <ul className="help-list">
            <li>Pick a bot and a demo user on the left. The user is sent to the API as the X-User-Id header.</li>
            <li>When the bot needs your input or approval, a card appears in the chat. Nothing is booked until you approve.</li>
            <li>Agent steps show which graph nodes and tools ran, and how long each took.</li>
            <li>The chart icon opens the run trace: each request and the events streamed back.</li>
            <li>The speech-bubble icon starts a new conversation (a new thread ID).</li>
          </ul>
        </Modal>
      )}
    </div>
  );
}

function SessionDetails({ bot, chat }: { bot: BotConfig; chat: ChatController }) {
  const { users, userId } = useUser();
  const health = useHealth();
  const user = users.find((u) => u.user_id === userId);

  const download = () => {
    const data = {
      bot: bot.id,
      user_id: userId,
      thread_id: chat.threadId,
      exported_at: new Date().toISOString(),
      messages: chat.messages.map(({ role, text, at, detail }) => ({ role, text, detail, at: new Date(at).toISOString() })),
      runs: chat.runs,
    };
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = `${bot.id}-${chat.threadId.slice(0, 8)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const apiStatus = {
    mock: "Mock API (no backend called)",
    checking: "Checking…",
    ok: "Connected",
    down: "Unreachable",
  }[health.state];

  return (
    <>
      <dl className="kv">
        <dt>Bot</dt>
        <dd>
          {bot.name} <code>/api/bots/{bot.id}</code>
        </dd>
        <dt>User</dt>
        <dd>{user?.display_name ?? "None selected"}</dd>
        <dt>User ID</dt>
        <dd>
          <code>{userId ?? "—"}</code> {userId && <CopyButton text={userId} label="Copy user ID" />}
        </dd>
        <dt>Thread ID</dt>
        <dd>
          <code>{chat.threadId}</code> <CopyButton text={chat.threadId} label="Copy thread ID" />
        </dd>
        <dt>Started</dt>
        <dd>{new Date(chat.startedAt).toLocaleString()}</dd>
        <dt>Messages</dt>
        <dd>{chat.messages.filter((m) => m.role === "user" || m.role === "assistant").length}</dd>
        <dt>API</dt>
        <dd>
          <span className={`api-dot ${health.state}`} aria-hidden /> {apiStatus}
          {!usingMock && <span className="muted"> · GET /api/health</span>}
        </dd>
      </dl>
      <div className="modal-actions">
        <button className="secondary-btn" onClick={download} disabled={chat.messages.length === 0}>
          Download transcript (JSON)
        </button>
        <button className="secondary-btn" onClick={chat.newChat}>
          Start new chat
        </button>
      </div>
    </>
  );
}
