"use client";

import { useEffect, useState } from "react";
import { DashboardPage } from "./components/dashboard-page";
import { Icon } from "./components/icons";
import { LoginScreen } from "./components/login-screen";
import type { AuthUser } from "./lib/api";
import { AUTH_EXPIRED_EVENT, getMe } from "./lib/api";

export default function Home() {
  const [user, setUser] = useState<AuthUser | null | undefined>(undefined);

  useEffect(() => {
    let active = true;

    getMe()
      .then((currentUser) => {
        if (active) setUser(currentUser);
      })
      .catch(() => {
        if (active) setUser(null);
      });

    const handleExpired = () => setUser(null);
    window.addEventListener(AUTH_EXPIRED_EVENT, handleExpired);
    return () => {
      active = false;
      window.removeEventListener(AUTH_EXPIRED_EVENT, handleExpired);
    };
  }, []);

  if (user === undefined) {
    return (
      <div className="auth-loading">
        <span className="brand-mark large">
          <span />
          <span />
          <span />
          <span />
        </span>
        <div>
          <strong>Quesito</strong>
          <span>Opening your workspace…</span>
        </div>
        <Icon name="refresh" size={18} />
      </div>
    );
  }

  if (!user) {
    return <LoginScreen onAuthenticated={setUser} />;
  }

  return (
    <DashboardPage
      user={user}
      onUserChange={setUser}
      onLoggedOut={() => setUser(null)}
    />
  );
}
