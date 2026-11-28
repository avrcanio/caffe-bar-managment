"use client";

import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import { apiRequest } from "@/lib/api";

type AuthGuardProps = {
  children: React.ReactNode;
};

export default function AuthGuard({ children }: AuthGuardProps) {
  const path = usePathname() ?? "";
  const [checkedPath, setCheckedPath] = useState<string | null>(null);
  const isPublic = path === "/login" || path === "/download" || path.startsWith("/inventory");

  useEffect(() => {
    if (isPublic) return;
    let cancelled = false;
    const run = async () => {
      try {
        await apiRequest("/api/me/");
      } catch {
        // apiRequest already handles redirect on 401.
      } finally {
        if (!cancelled) setCheckedPath(path);
      }
    };
    run();
    return () => { cancelled = true; };
  }, [isPublic, path]);

  return (
    <>
      {children}
      {!isPublic && checkedPath !== path ? (
        <div className="fixed inset-0 z-60 flex items-center justify-center bg-black/40 backdrop-blur-sm">
          <div className="rounded-2xl border border-black/10 bg-white/90 px-6 py-4 text-sm text-black/70 shadow-[0_18px_40px_rgba(10,10,10,0.2)]">
            Provjera prijave...
          </div>
        </div>
      ) : null}
    </>
  );
}
