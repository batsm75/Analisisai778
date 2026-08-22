import React, { useEffect, useState } from "react";
import { API_BASE } from "@/lib/api";

/**
 * Renders an image stored in Object Storage. Fetches through backend
 * (which authenticates via cookie) then displays as blob URL.
 */
export default function ChartImage({ path, alt, className = "" }) {
  const [blobUrl, setBlobUrl] = useState(null);
  const [err, setErr] = useState(false);

  useEffect(() => {
    let revoke = null;
    let mounted = true;
    (async () => {
      try {
        const r = await fetch(`${API_BASE}/files/${path}`, { credentials: "include" });
        if (!r.ok) throw new Error("fetch failed");
        const blob = await r.blob();
        const url = URL.createObjectURL(blob);
        revoke = url;
        if (mounted) setBlobUrl(url);
      } catch {
        if (mounted) setErr(true);
      }
    })();
    return () => {
      mounted = false;
      if (revoke) URL.revokeObjectURL(revoke);
    };
  }, [path]);

  if (err) {
    return (
      <div className={`bg-[#0A0A0A] border border-dashed border-[#333] flex items-center justify-center text-[10px] font-mono text-zinc-600 ${className}`}>
        IMAGE UNAVAILABLE
      </div>
    );
  }
  if (!blobUrl) {
    return (
      <div className={`bg-[#0A0A0A] border border-[#222] flex items-center justify-center text-[10px] font-mono text-zinc-500 ${className}`}>
        <span className="cursor-blink">LOADING</span>
      </div>
    );
  }
  return <img src={blobUrl} alt={alt || "chart"} className={className} />;
}
