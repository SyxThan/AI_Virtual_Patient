"use client";

import Image from "next/image";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useAuth } from "@/components/auth/AuthProvider";
import type { components } from "@/lib/api-client/schema";
import { API_URL, authHeaders } from "@/lib/sessionAuth";
import vi from "../../../messages/vi.json";

const t = vi.practiceXp;
const a = vi.practiceAwards;
const items: Record<string, string[]> = a.items;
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
    let timer: number | undefined;
    const url = endpoint + (session ? "?session_id=" + encodeURIComponent(session) : "");
    fetch(url, { headers: authHeaders(), signal: controller.signal, cache: "no-store" })
      .then(async (res) => {
        if (res.status === 404) return "off";
        if (!res.ok) throw Error();
        return res.json();
      })
      .then((value: Summary | "off") => {
        if (controller.signal.aborted) return;
        setData(value);
        // The worker commits evaluation and session state separately.
        if (session && value !== "off" && !value.result && attempt === 0) {
          timer = window.setTimeout(() => retry(1), 1200);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) setData("error");
      });
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [session, attempt]);
  if (data === "off") return null;
  if (!data)
    return (
      <p role="status" className="sr-only">
        {t.loading}
      </p>
    );
  if (data === "error")
    return (
      <p className="text-sm text-ink-muted">
        {t.error}{" "}
        <button
          className="underline"
          onClick={() => {
            setData(null);
            retry((x) => x + 1);
          }}
        >
          {t.retry}
        </button>
      </p>
    );
  if (session) {
    const r = data.result;
    if (!r) return null;
    return (
      <details className="my-4 rounded-card bg-mint-soft p-4 text-mint-ink">
        <summary className="cursor-pointer font-semibold">
          {t.title} · +{r.xp} XP {r.improved && " · " + t.improved}
        </summary>
        {r.unlocked.map((k) => (
          <div key={k} className="flex items-center gap-2">
            <Emblem name={k} />
            {items[k][0]}
          </div>
        ))}
        <p className="my-2">
          {t.current} {r.scores.at(-1)} · {t.previous} {r.scores.at(-2) ?? "—"} · {t.best} {r.best}
        </p>
        <p className="text-sm">{r.scores.length > 1 ? t.trend : t.noPrevious}</p>
        {r.scores.length > 1 && (
          <ol className="flex flex-wrap items-end gap-2">
            {r.scores.map((s, i) => (
              <li key={i} className="text-center text-xs">
                {s}
                <div className="w-7 rounded-t bg-primary" style={{ height: 2 + s / 2 }} />
              </li>
            ))}
          </ol>
        )}
      </details>
    );
  }
  return (
    <section aria-label={t.title} className="my-5 space-y-4 rounded-tile bg-surface p-5 text-ink shadow-lift">
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="rounded-card bg-ink p-5 text-white">
          <Image
            src={"/gamification/level" + Math.min(4, data.level) + ".webp"}
            alt=""
            width={68}
            height={68}
            unoptimized
            className="float-right"
          />
          <p>
            {t.level} {data.level}
          </p>
          <strong className="font-display text-3xl">{data.xp} XP</strong>
          <div
            role="progressbar"
            aria-label={t.title}
            aria-valuenow={500 - data.remaining}
            aria-valuemax={500}
            className="my-3 h-2 overflow-hidden rounded-full bg-white/25"
          >
            <div
              className="h-full rounded-full bg-[#5EEAD4]"
              style={{ width: (500 - data.remaining) / 5 + "%" }}
            />
          </div>
          <p className="text-sm">
            {data.remaining} {t.remaining}
          </p>
        </div>
        <div className="space-y-2 self-center">
          <h2 className="font-display text-xl font-bold">{t.title}</h2>
          <p className="text-sm text-ink-muted">{data.xp ? t.rules : t.empty}</p>
          {!profile && (
            <Link className="block font-semibold text-primary underline" href="/profile">
              {t.profile}
            </Link>
          )}
        </div>
      </div>
      <Collection data={data} profile={profile} />
      <Weekly compact={!profile} />
    </section>
  );
}

function Weekly({ compact }: { compact: boolean }) {
  const [previous, setPrevious] = useState(false);
  const [page, setPage] = useState(0);
  const [refresh, reload] = useState(0);
  const [saving, save] = useState(false);
  const [board, update] = useState<components["schemas"]["Board"] | "error" | null>(null);
  const b = vi.activityBoard;
  useEffect(() => {
    const controller = new AbortController();
    fetch(endpoint + "/weekly?previous=" + previous + "&page=" + page, {
      headers: authHeaders(),
      cache: "no-store",
      signal: controller.signal,
    })
      .then((res) => {
        if (!res.ok) throw Error();
        return res.json();
      })
      .then((data) => {
        if (!controller.signal.aborted) update(data);
      })
      .catch(() => {
        if (!controller.signal.aborted) update("error");
      });
    return () => controller.abort();
  }, [previous, page, refresh]);
  async function toggle(join: boolean) {
    save(true);
    try {
      const res = await fetch(endpoint + "/participation", {
        method: "PUT",
        headers: { ...authHeaders(), "Content-Type": "application/json" },
        body: JSON.stringify({ join }),
      });
      if (!res.ok) throw Error();
      update(null);
      setPage(0);
      reload((x) => x + 1);
    } catch {
      update("error");
    } finally {
      save(false);
    }
  }
  if (!board) return <p role="status">{t.loading}</p>;
  if (board === "error")
    return (
      <button className="underline" onClick={() => reload((x) => x + 1)}>
        {t.error} {t.retry}
      </button>
    );
  const place = board.joined ? (board.position ?? b.none) : b.hidden;
  if (compact)
    return (
      <p className="text-sm">
        {b.week} · {b.position} · {place}
      </p>
    );
  return (
    <section className="space-y-3 border-t border-line pt-4">
      <h3 className="text-xl font-bold">{b.title}</h3>
      <p className="text-sm text-ink-muted">{b.rule}</p>
      <select
        className="rounded-control border border-line-strong p-2"
        aria-label={b.title}
        value={Number(previous)}
        onChange={(e) => {
          update(null);
          setPage(0);
          setPrevious(e.target.value === "1");
        }}
      >
        <option value="0">{b.week}</option>
        <option value="1">{b.last}</option>
      </select>
      <p>
        {board.start} – {board.end}
      </p>
      <p className="rounded-card bg-mint-soft p-3 font-semibold text-mint-ink">
        {b.position} · {place}
      </p>
      <ul>
        {board.entries.map((row, i) => (
          <li key={i} className="flex flex-wrap justify-between gap-2 border-b border-line py-3">
            <span>
              #{row.rank} · {row.nickname} {row.mine && "(" + b.mine + ")"}
            </span>
            <strong>{row.xp} XP</strong>
          </li>
        ))}
      </ul>
      {!board.entries.length && <p>{b.empty}</p>}
      {page > 0 && (
        <button
          className="mr-4 underline"
          onClick={() => {
            update(null);
            setPage(page - 1);
          }}
        >
          {b.back}
        </button>
      )}
      {board.more && (
        <button
          className="underline"
          onClick={() => {
            update(null);
            setPage(page + 1);
          }}
        >
          {b.next}
        </button>
      )}
      <p className="text-sm text-ink-muted">{board.joined ? b.joined : b.privacy}</p>
      <button
        className="rounded-control bg-primary px-4 py-3 font-semibold text-white"
        disabled={saving}
        onClick={() => toggle(!board.joined)}
      >
        {board.joined ? b.leave : b.join}
      </button>
    </section>
  );
}

function Emblem({ name, locked = false }: { name: string; locked?: boolean }) {
  return (
    <Image
      alt=""
      width={52}
      height={52}
      unoptimized
      src={"/gamification/" + name + ".webp"}
      className={locked ? "grayscale opacity-50" : ""}
    />
  );
}

function Collection({ data, profile }: { data: Summary; profile?: boolean }) {
  const recent = Object.keys(data.awards).at(-1);
  const active = Object.values(data.activity).some(Boolean);
  return (
    <>
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="rounded-card bg-mint-soft p-4 text-mint-ink">
          <strong>
            {a.goal} · {Math.min(data.days, 3)}/3 {a.days}
          </strong>
          <p>
            {a.chain} · {data.streak}
          </p>
        </div>
        {recent && (
          <div className="flex items-center gap-3 rounded-card bg-sand-soft px-4 py-2 text-sand-ink">
            <Emblem name={recent} />
            <span>
              {a.recent}
              <br />
              <strong>{items[recent][0]}</strong>
            </span>
          </div>
        )}
      </div>
      <details open={profile}>
        <summary className="cursor-pointer font-bold">
          {a.collection} · {Object.keys(data.awards).length}/6
        </summary>
        <ul className="mt-3 grid gap-3 md:grid-cols-2">
          {Object.entries(items).map(([k, [name, rule]]) => (
            <li key={k} className="flex items-center gap-3 rounded-card border border-line p-3">
              <Emblem name={k} locked={!data.awards[k]} />
              <div className="text-sm">
                <strong>{name}</strong>
                <p>{rule}</p>
                <p className="text-ink-muted">
                  {data.awards[k] ? a.earned + " · " + data.awards[k] : a.locked}
                </p>
              </div>
            </li>
          ))}
        </ul>
      </details>
      <details open={profile}>
        <summary className="cursor-pointer font-bold">{a.activity}</summary>
        {!active ? (
          <p>{a.empty}</p>
        ) : (
          <ol className="mt-3 grid grid-cols-7 gap-1">
            {Object.entries(data.activity).map(([date, n]) => {
              const label = date + " · " + n + " " + a.times;
              return (
                <li
                  key={date}
                  title={label}
                  aria-label={label}
                  className={
                    "rounded-md py-2 text-center text-xs " +
                    (n > 1
                      ? "bg-primary text-white"
                      : n
                        ? "bg-mint-soft text-mint-ink"
                        : "bg-canvas text-ink-muted")
                  }
                >
                  <span className="block">
                    {date.slice(8)}/{date.slice(5, 7)}
                  </span>
                  <strong>{n}</strong>
                </li>
              );
            })}
          </ol>
        )}
      </details>
    </>
  );
}
