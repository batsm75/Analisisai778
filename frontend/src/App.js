import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import api, { saveToken, getToken, clearToken } from "./lib/api";
import Layout from "./components/Layout";
import Analyze from "./pages/Analyze";
import Result from "./pages/Result";
import Prediction from "./pages/Prediction";
import History from "./pages/History";
import HistoryDetail from "./pages/HistoryDetail";
import Settings from "./pages/Settings";
import Guide from "./pages/Guide";
import { Activity, AlertCircle } from "lucide-react";

const AuthCtx = createContext(null);
export const useAuth = () => useContext(AuthCtx);

const DEVICE_KEY = "apexquant_device_id";

const getDeviceId = () => {
  try {
    let id = localStorage.getItem(DEVICE_KEY);
    if (!id) {
      id = `dev_${Math.random().toString(36).slice(2)}${Date.now().toString(36)}`;
      localStorage.setItem(DEVICE_KEY, id);
    }
    return id;
  } catch {
    return null;
  }
};

function Booting({ label = "MENYIAPKAN TERMINAL" }) {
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

function BootError({ detail, onRetry }) {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center gap-5 bg-term-bg px-6 text-center">
      <AlertCircle className="w-8 h-8 text-term-sell" />
      <div className="label text-term-sell">TERMINAL TIDAK DAPAT DIMUAT</div>
      <div className="text-xs text-[#8b949e] max-w-md leading-relaxed" data-testid="boot-error-detail">
        {detail}
      </div>
      <button data-testid="boot-retry-btn" onClick={onRetry} className="btn-amber px-6 py-3 text-xs">
        COBA LAGI
      </button>
    </div>
  );
}

function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const bootstrap = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      if (getToken()) {
        try {
          const me = await api.get("/auth/me");
          setUser(me.data);
          setLoading(false);
          return;
        } catch (e) {
          if (e?.response?.status === 401) clearToken();
          else throw e;
        }
      }
      const res = await api.post("/auth/device", { device_id: getDeviceId() });
      saveToken(res.data.session_token);
      setUser(res.data.user);
    } catch (e) {
      setError(e?.response?.data?.detail || e?.message || "Gagal terhubung ke server");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    bootstrap();
  }, [bootstrap]);

  if (loading) return <Booting />;
  if (!user) return <BootError detail={error} onRetry={bootstrap} />;

  return <AuthCtx.Provider value={{ user, setUser }}>{children}</AuthCtx.Provider>;
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Layout>
          <Routes>
            <Route path="/terminal" element={<Analyze />} />
            <Route path="/result/:id" element={<Result />} />
            <Route path="/prediction" element={<Prediction />} />
            <Route path="/history" element={<History />} />
            <Route path="/history/:id" element={<HistoryDetail />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="/guide" element={<Guide />} />
            <Route path="*" element={<Navigate to="/terminal" replace />} />
          </Routes>
        </Layout>
      </AuthProvider>
    </BrowserRouter>
  );
}
