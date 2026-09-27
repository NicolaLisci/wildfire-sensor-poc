import { useEffect, useRef, useState, type ReactNode } from "react";
import { useI18n } from "../i18n.tsx";

/** Scrolling area that shows a fade and a hint while more content is below. */
export function ScrollPanel({ children, actions }: { children: ReactNode; actions?: ReactNode }) {
  const { t } = useI18n();
  const ref = useRef<HTMLDivElement>(null);
  const [more, setMore] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const check = () => setMore(el.scrollHeight - el.scrollTop - el.clientHeight > 8);
    check();
    el.addEventListener("scroll", check, { passive: true });
    const ro = new ResizeObserver(check);
    ro.observe(el);
    Array.from(el.children).forEach((c) => ro.observe(c));
    return () => { el.removeEventListener("scroll", check); ro.disconnect(); };
  }, [children]);
  return (
    <div className="panel">
      <div className="panel-scroll" ref={ref}>{children}</div>
      {more && (
        <button type="button" className="more-below" onClick={() => ref.current?.scrollBy({ top: ref.current.clientHeight * 0.7, behavior: "smooth" })}>
          {t("More settings below")} ↓
        </button>
      )}
      {actions && <div className="panel-actions">{actions}</div>}
    </div>
  );
}
