import { Navigate, Outlet, Route, Routes } from "react-router-dom";
import { Header } from "./components/Header";
import { BotPage } from "./pages/BotPage";
import { HomePage } from "./pages/HomePage";
import { UserProvider } from "./UserContext";

function Layout() {
  return (
    <div className="app">
      <Header />
      <Outlet />
    </div>
  );
}

export default function App() {
  return (
    <UserProvider>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<HomePage />} />
          <Route path="bots/:botId" element={<BotPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </UserProvider>
  );
}
