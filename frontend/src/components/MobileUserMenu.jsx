import React, { useState, useRef, useEffect } from "react";
import { MoreVertical, LogOut, User } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

export default function MobileUserMenu() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    const onClick = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  return (
    <div className="md:hidden relative" ref={ref}>
      <button
        data-testid="mobile-user-menu-btn"
        onClick={() => setOpen((o) => !o)}
        className="p-1.5 border border-[#333] text-zinc-400 hover:border-[#FFB000] hover:text-[#FFB000]"
      >
        <MoreVertical className="w-4 h-4" strokeWidth={1.75} />
      </button>
      {open && (
        <div
          data-testid="mobile-user-menu"
          className="absolute right-0 top-full mt-1 w-56 bg-[#0A0A0A] border border-[#333] shadow-xl z-50"
        >
          <div className="p-3 border-b border-[#222] flex items-center gap-2">
            {user?.picture ? (
              <img src={user.picture} alt="" className="w-8 h-8 border border-[#333]" />
            ) : (
              <div className="w-8 h-8 border border-[#333] bg-[#111] flex items-center justify-center font-mono text-[#FFB000] text-xs">
                <User className="w-4 h-4" strokeWidth={1.5} />
              </div>
            )}
            <div className="min-w-0">
              <div className="text-[11px] text-zinc-200 truncate" data-testid="mobile-user-name">{user?.name}</div>
              <div className="text-[10px] text-zinc-500 truncate font-mono">{user?.email}</div>
            </div>
          </div>
          <button
            data-testid="mobile-btn-logout"
            onClick={() => { setOpen(false); logout(); }}
            className="w-full flex items-center gap-2 px-3 py-2.5 text-[11px] font-mono tracking-widest text-zinc-300 hover:bg-[#111] hover:text-[#FF003C] transition-colors"
          >
            <LogOut className="w-3.5 h-3.5" /> LOGOUT
          </button>
        </div>
      )}
    </div>
  );
}
