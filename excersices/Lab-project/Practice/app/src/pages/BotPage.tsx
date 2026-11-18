import { Link, useParams } from "react-router-dom";
import { Composer } from "../components/Composer";
import { InterruptCard } from "../components/InterruptCard";
import { MessageList } from "../components/MessageList";
import { findBot, type BotConfig } from "../config/bots";
import { useChat } from "../hooks/useChat";
import { useUser } from "../UserContext";

export function BotPage() {
  const { botId } = useParams();
  const bot = findBot(botId);

  if (!bot) {
    return (
      <main className="centered">
        <p>
          No bot called “{botId}”. <Link to="/">Pick one</Link>.
        </p>
      </main>
    );
  }
  if (bot.status === "coming-soon") {
    return (
      <main className="centered">
        <h1>{bot.name}</h1>
        <p className="muted">{bot.description}</p>
      </main>
    );
  }
  // key = bot id, so switching bots gives a fresh chat component.
  return <Chat key={bot.id} bot={bot} />;
}

function Chat({ bot }: { bot: BotConfig }) {
  const { userId, error: userError } = useUser();
  const chat = useChat(bot.id, userId);

  const blockedReason = !userId
    ? "Pick a user first"
    : chat.interrupt
      ? "Answer the card above first"
      : undefined;

  return (
    <main className="chat">
      <div className="chat-bar">
        <div>
          <h1>{bot.name}</h1>
          <p className="muted">{bot.tagline}</p>
        </div>
        <div className="chat-bar-right">
          <span className="thread" title={chat.threadId}>
            thread {chat.threadId.slice(0, 8)}
          </span>
          <button className="btn" onClick={chat.newChat}>
            New chat
          </button>
        </div>
      </div>

      {userError && <div className="error">Could not load users: {userError}</div>}

      {chat.messages.length === 0 && !chat.streaming ? (
        <div className="empty">
          <p className="muted">{bot.description}</p>
          <div className="suggestions">
            {bot.suggestions.map((s) => (
              <button key={s} className="chip" disabled={!userId} onClick={() => chat.send(s)}>
                {s}
              </button>
            ))}
          </div>
        </div>
      ) : (
        <MessageList
          messages={chat.messages}
          streaming={chat.streaming}
          footer={
            chat.interrupt && (
              <InterruptCard interrupt={chat.interrupt} disabled={chat.streaming} onRespond={chat.respond} />
            )
          }
        />
      )}

      {chat.error && <div className="error">{chat.error}</div>}

      <Composer
        placeholder={bot.placeholder}
        disabled={!!blockedReason || chat.streaming}
        disabledReason={blockedReason}
        streaming={chat.streaming}
        onSend={chat.send}
        onStop={chat.stop}
      />
    </main>
  );
}
