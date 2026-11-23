import { Navigate, Route, Routes } from "react-router-dom";
import { BOTS } from "./config/bots";
import { BotPage } from "./pages/BotPage";
import { UserProvider } from "./UserContext";

const DEFAULT_BOT = BOTS.find((b) => b.status === "ready")?.id ?? BOTS[0].id;

export default function App() {
  return (
    <UserProvider>
      <Routes>
        <Route path="bots/:botId" element={<BotPage />} />
        <Route path="*" element={<Navigate to={`/bots/${DEFAULT_BOT}`} replace />} />
      </Routes>
    </UserProvider>
  );
}
