import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  useLocation,
  useNavigate,
} from "react-router-dom";
import api from "./lib/api";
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
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    // CRITICAL: If returning from OAuth callback, skip the /me check.
    if (window.location.hash?.includes("session_id=")) {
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

  useEffect(() => {
    if (hasProcessed.current) return;
    hasProcessed.current = true;
    const hash = window.location.hash || "";
    const sessionId = new URLSearchParams(hash.replace(/^#/, "")).get("session_id");
    (async () => {
      try {
        const res = await api.post("/auth/google", { session_id: sessionId });
        setUser(res.data.user);
        window.history.replaceState(null, "", "/terminal");
        navigate("/terminal", { replace: true, state: { user: res.data.user } });
      } catch (e) {
        setError("Login gagal. Silakan coba lagi.");
        setTimeout(() => navigate("/login", { replace: true }), 1800);
      }
    })();
  }, [navigate, setUser]);

  return <Booting label={error || "MEMVERIFIKASI IDENTITAS GOOGLE"} />;
}

function Protected({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <Booting />;
  if (!user) return <Navigate to="/login" replace />;
  return <Layout>{children}</Layout>;
}

function AppRouter() {
  const location = useLocation();
  if (location.hash?.includes("session_id=")) return <AuthCallback />;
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
