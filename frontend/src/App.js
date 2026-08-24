import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  useLocation,
  useNavigate,
} from "react-router-dom";
import api, { saveToken, clearToken } from "./lib/api";
import Layout from "./components/Layout";
import Login from "./pages/Login";
import Analyze from "./pages/Analyze";
import Result from "./pages/Result";
import Prediction from "./pages/Prediction";
import History from "./pages/History";
import HistoryDetail from "./pages/HistoryDetail";
import Settings from "./pages/Settings";
import Guide from "./pages/Guide";
import { Activity } from "lucide-react";

const AuthCtx = createContext(null);
export const useAuth = () => useContext(AuthCtx);

function Booting({ label = "MENGHUBUNGKAN TERMINAL" }) {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center gap-4 bg-term-bg">
      <Activity className="w-8 h-8 text-term-amber animate-pulse" />
      <div className="label text-term-amber">{label}</div>
      <div className="w-48 h-[2px] bg-term-line overflow-hidden">
        <div className="h-full w-1/3 bg-term-amber animate-ticker" />
      </div>
    </div>
  );
}

function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const checkAuth = useCallback(async () => {
    try {
      const res = await api.get("/auth/me");
      setUser(res.data);
    } catch (e) {
      if (e?.response?.status === 401) clearToken();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    // CRITICAL: If returning from OAuth callback, skip the /me check.
    if (window.location.hash?.includes("session_id=") || window.location.search?.includes("session_id=")) {
      setLoading(false);
      return;
    }
    checkAuth();
  }, [checkAuth]);

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } catch {
      /* ignore */
    }
    clearToken();
    setUser(null);
    window.location.href = "/login";
  };

  return (
    <AuthCtx.Provider value={{ user, setUser, loading, checkAuth, logout }}>
      {children}
    </AuthCtx.Provider>
  );
}

function AuthCallback() {
  const navigate = useNavigate();
  const { setUser } = useAuth();
  const hasProcessed = React.useRef(false);
  const [error, setError] = useState("");

  const readSessionId = () => {
    const fromHash = new URLSearchParams((window.location.hash || "").replace(/^#/, "")).get("session_id");
    if (fromHash) return fromHash;
    return new URLSearchParams(window.location.search || "").get("session_id");
  };

  useEffect(() => {
    if (hasProcessed.current) return;
    hasProcessed.current = true;
    const sessionId = readSessionId();

    const exchange = async (attempt = 1) => {
      try {
        if (!sessionId) throw new Error("session_id tidak ditemukan di URL");
        const res = await api.post("/auth/google", { session_id: sessionId });
        saveToken(res.data.session_token);
        setUser(res.data.user);
        window.history.replaceState(null, "", "/terminal");
        navigate("/terminal", { replace: true, state: { user: res.data.user } });
      } catch (e) {
        const detail = e?.response?.data?.detail;
        const status = e?.response?.status;
        // Jaringan mobile sering putus di percobaan pertama -> retry sekali.
        if (!status && attempt === 1) {
          setTimeout(() => exchange(2), 1200);
          return;
        }
        clearToken();
        setError(detail || e?.message || "Login gagal");
      }
    };
    exchange();
  }, [navigate, setUser]);

  if (error) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center gap-5 bg-term-bg px-6 text-center">
        <Activity className="w-8 h-8 text-term-sell" />
        <div className="label text-term-sell">LOGIN GAGAL</div>
        <div className="text-xs text-[#8b949e] max-w-md leading-relaxed" data-testid="auth-error-detail">
          {error}
        </div>
        <button
          data-testid="auth-retry-btn"
          onClick={() => {
            // REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
            const redirectUrl = window.location.origin + "/terminal";
            window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
          }}
          className="btn-amber px-6 py-3 text-xs"
        >
          COBA LOGIN LAGI
        </button>
        <button
          onClick={() => {
            window.history.replaceState(null, "", "/login");
            window.location.reload();
          }}
          className="label hover:text-term-amber transition-colors"
        >
          KEMBALI KE HALAMAN LOGIN
        </button>
      </div>
    );
  }

  return <Booting label="MEMVERIFIKASI IDENTITAS GOOGLE" />;
}

function Protected({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <Booting />;
  if (!user) return <Navigate to="/login" replace />;
  return <Layout>{children}</Layout>;
}

function AppRouter() {
  const location = useLocation();
  if (location.hash?.includes("session_id=") || location.search?.includes("session_id=")) {
    return <AuthCallback />;
  }
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/terminal" element={<Protected><Analyze /></Protected>} />
      <Route path="/result/:id" element={<Protected><Result /></Protected>} />
      <Route path="/prediction" element={<Protected><Prediction /></Protected>} />
      <Route path="/history" element={<Protected><History /></Protected>} />
      <Route path="/history/:id" element={<Protected><HistoryDetail /></Protected>} />
      <Route path="/settings" element={<Protected><Settings /></Protected>} />
      <Route path="/guide" element={<Protected><Guide /></Protected>} />
      <Route path="*" element={<Navigate to="/terminal" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRouter />
      </AuthProvider>
    </BrowserRouter>
  );
}
