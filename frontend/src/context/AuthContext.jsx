import { createContext, useCallback, useEffect, useMemo, useState } from "react";

import { getUserProfile, loginUser } from "../services/authService";

const AuthContext = createContext(null);
const STORAGE_KEY = "crypto-paper-trader-user";


function readStoredUser() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    localStorage.removeItem(STORAGE_KEY);
    return null;
  }
}


export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => readStoredUser());
  const [loading, setLoading] = useState(true);

  const persistUser = useCallback((nextUser) => {
    setUser(nextUser);
    if (nextUser) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(nextUser));
    } else {
      localStorage.removeItem(STORAGE_KEY);
    }
  }, []);

  useEffect(() => {
    let active = true;

    async function refreshProfile() {
      const storedUser = readStoredUser();

      if (!storedUser?.id) {
        if (active) setLoading(false);
        return;
      }

      try {
        const data = await getUserProfile(storedUser.id);
        if (active) persistUser(data.user);
      } catch {
        if (active) persistUser(null);
      } finally {
        if (active) setLoading(false);
      }
    }

    refreshProfile();

    return () => {
      active = false;
    };
  }, [persistUser]);

  const login = useCallback(
    async ({ email, password }) => {
      const data = await loginUser({ email, password });
      persistUser(data.user);
      return data.user;
    },
    [persistUser]
  );

  const logout = useCallback(() => {
    persistUser(null);
  }, [persistUser]);

  const value = useMemo(
    () => ({
      user,
      isAuthenticated: !!user,
      loading,
      login,
      logout,
      setUser: persistUser,
    }),
    [loading, login, logout, persistUser, user]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export default AuthContext;
