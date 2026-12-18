"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useAuth } from "@/components/auth/AuthProvider";
import type { components } from "@/lib/api-client/schema";
import { API_URL, authHeaders } from "@/lib/sessionAuth";
import vi from "../../../messages/vi.json";

const t = vi.practiceXp;
type Summary = components["schemas"]["Progress"];
const endpoint = API_URL + "/api/v1/me/gamification";
type Props = { session?: string; profile?: boolean };

export default function Progress(props: Props) {
  const { status, email } = useAuth();
  return status === "signedIn" ? <Panel key={JSON.stringify([email, props.session])} {...props} /> : null;
}

function Panel({ session, profile }: Props) {
  const [data, setData] = useState<Summary | null | "error" | "off">(null);
  const [attempt, retry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    const url = endpoint + (session ? "?session_id=" + encodeURIComponent(session) : "");
    fetch(url, { headers: authHeaders(), signal: controller.signal, cache: "no-store" })
      .then(async res => {
        if (res.status === 404) return "off";
        if (!res.ok) throw Error();
        return res.json();
      })
      .then(value => { if (!controller.signal.aborted) setData(value); })
      .catch(() => { if (!controller.signal.aborted) setData("error"); });
    return () => controller.abort();
  }, [session, attempt]);
  if (data === "off") return null;
  if (!data) return <p role="status" className="sr-only">{t.loading}</p>;
  if (data === "error") return <p className="text-sm text-ink-muted">{t.error} <button className="underline" onClick={() => { setData(null); retry(x => x+1); }}>{t.retry}</button></p>;
  if (session) {
    const r = data.result;
    if (!r) return null;
    return <details className="my-4 rounded-card bg-mint-soft p-4 text-mint-ink">
      <summary className="cursor-pointer font-semibold">{t.title} · +{r.xp} XP {r.improved && " · "+t.improved}</summary>
      <p className="my-2">{t.current} {r.scores.at(-1)} · {t.previous} {r.scores.at(-2) ?? "—"} · {t.best} {r.best}</p>
      <p className="text-sm">{t.trend}</p>
      <ol className="flex flex-wrap items-end gap-2">{r.scores.map((s,i) =>
        <li key={i} className="text-center text-xs">{s}<div className="w-7 rounded-t bg-primary" style={{height: 2+s/2}} /></li>)}</ol>
    </details>;
  }
  return <section aria-label={t.title} className="my-5 space-y-4 rounded-tile bg-surface p-5 text-ink shadow-lift">
    <div className="grid gap-3 sm:grid-cols-2">
      <div className="rounded-card bg-ink p-5 text-white">
        <p>{t.level} {data.level}</p>
        <strong className="font-display text-3xl">{data.xp} XP</strong>
        <progress className="my-2 block w-full accent-glow" aria-label={t.title} value={500-data.remaining} max={500} />
        <p className="text-sm">{data.remaining} {t.remaining}</p>
      </div>
      <div className="space-y-2 self-center">
        <h2 className="font-display text-xl font-bold">{t.title}</h2>
        <p className="text-sm text-ink-muted">{data.xp ? t.rules : t.empty}</p>
        {!profile && <Link className="block font-semibold text-primary underline" href="/profile">{t.profile}</Link>}
      </div>
    </div>
  </section>;
}
