// Dummy "login": pick one of the seeded users. The selected user_id is sent
// as the X-User-Id header on every request. Replace with Entra ID sign-in later.

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api, type DemoUser } from "./api";
import { loadString, saveString } from "./storage";

const KEY = "helpbots.userId";

interface UserState {
  users: DemoUser[];
  userId: string | null;
  setUserId: (id: string) => void;
  error: string | null;
}

const Ctx = createContext<UserState | null>(null);

export function UserProvider({ children }: { children: ReactNode }) {
  const [users, setUsers] = useState<DemoUser[]>([]);
  const [userId, setUserIdState] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .listUsers()
      .then((list) => {
        if (cancelled) return;
        setUsers(list);
        const saved = loadString(KEY);
        const pick = list.find((u) => u.user_id === saved) ?? list[0];
        setUserIdState(pick ? pick.user_id : null);
      })
      .catch((e: unknown) => {
        if (!cancelled) setError(e instanceof Error ? e.message : String(e));
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const setUserId = (id: string) => {
    setUserIdState(id);
    saveString(KEY, id);
  };

  return <Ctx.Provider value={{ users, userId, setUserId, error }}>{children}</Ctx.Provider>;
}

export function useUser(): UserState {
  const v = useContext(Ctx);
  if (!v) throw new Error("useUser must be used inside <UserProvider>");
  return v;
}
