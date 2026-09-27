import type { ReactNode } from "react";

/** Primary button that fills from left to right while a job runs. */
export function ProgressButton({ share, busy, children, ...rest }: { share: number | null; busy: boolean; children: ReactNode } & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  const pct = share === null ? null : Math.round(share * 100);
  return (
    <button
      {...rest}
      className={`primary progress-btn${busy ? " working" : ""} ${rest.className ?? ""}`}
      style={busy && pct !== null ? { backgroundImage: `linear-gradient(90deg, #185a4a ${pct}%, #5f8f82 ${pct}%)` } : undefined}
      aria-valuenow={busy && pct !== null ? pct : undefined}
    >
      {children}
    </button>
  );
}
