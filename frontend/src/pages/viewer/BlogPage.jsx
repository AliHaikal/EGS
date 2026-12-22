import React, { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Clock, Trophy } from "lucide-react";
import { GAMES, archiveApi, fmtMoney, tournamentsApi } from "../../api/coreApi";
import { GameMark, GameName, gameStyle } from "../../components/GameArt";
import { STATIC_POSTS } from "../../content/blog";

const day = (iso) => (iso ? new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }) : "");

/** Every article on the site as one list: written stories and guides, plus recaps and previews built from real data. */
export async function loadPosts() {
  const [past, tours] = await Promise.all([
    archiveApi.list({ page_size: 100 }).then((d) => d.results || []).catch(() => []),
    tournamentsApi.list({ page_size: 100 }).then((d) => d.results || []).catch(() => []),
  ]);
  const recaps = past.map((e) => ({
    slug: `recap-${e.id}`, kind: "Recap", game: e.game, big: e.champion || e.name, sub: e.champion ? "Champion" : "Final results", foot: e.organizer_name, title: e.champion ? `${e.champion} win ${e.name}` : `${e.name}: final results`,
    excerpt: `${e.event_type === "SCRIM" ? "Scrim" : "Tournament"} by ${e.organizer_name || "a partner organizer"}.${e.mvp ? ` MVP: ${e.mvp}.` : ""} Full standings inside.`,
    date: e.event_date, image: e.image,
  }));
  const previews = tours.filter((t) => t.status !== "CANCELLED").map((t) => ({
    slug: `event-${t.id}`, kind: t.status === "COMPLETED" ? "Report" : t.status === "ONGOING" ? "Live" : "Preview", game: t.game,
    big: t.event_type === "SCRIM" ? "Scrim" : fmtMoney(t.prize_pool), sub: t.status === "UPCOMING" ? `${Math.max(t.max_participants - t.registered_count, 0)} slots open` : t.status === "ONGOING" ? "Live now" : "Final report", foot: t.name,
    title: t.status === "COMPLETED" ? `${t.name}: the final report` : t.status === "ONGOING" ? `${t.name} is live: follow the standings` : `${t.name} opens: ${Math.max(t.max_participants - t.registered_count, 0)} slots${t.event_type !== "SCRIM" ? `, ${fmtMoney(t.prize_pool)} up for grabs` : ", no pressure"}`,
    excerpt: `${t.game} · ${t.format.replace(/_/g, " ").toLowerCase()} · ${t.registered_count}/${t.max_participants} teams${t.event_type !== "SCRIM" ? ` · Rs. ${Number(t.prize_pool).toLocaleString("en-PK")} prize pool` : ""}.`,
    date: t.start_date,
  }));
  const all = [...STATIC_POSTS, ...recaps, ...previews];
  return all.sort((a, b) => String(b.date || "").localeCompare(String(a.date || "")));
}

/** Poster-style cover: game colour, the game logo as a giant watermark, and the one fact that matters in big type. */
export function PostCover({ p, size = "md" }) {
  const big = p.big || (p.game ? p.game : p.kind === "Story" ? "Our story" : "EGS guide");
  const sub = p.sub || (p.kind === "Guide" ? "How it works" : p.kind === "Story" ? "Why we built EGS" : p.kind);
  return (
    <div className={`cover cover-${size}`} style={gameStyle(p.game)}>
      {p.image && <img src={p.image} alt="" loading="lazy" />}
      <div className="cover-mark" aria-hidden="true">{p.game ? <GameMark game={p.game} size={300} /> : <span className="cover-wordmark">EGS</span>}</div>
      <span className={`kind kind-${p.kind.toLowerCase()}`}>{p.kind}</span>
      <div className="cover-text">
        <span className="cover-sub">{p.kind === "Recap" && <Trophy size={14} />}{sub}</span>
        <b className="cover-big">{big}</b>
        {p.foot && <span className="cover-foot">{p.foot}</span>}
      </div>
    </div>
  );
}

export function PostCard({ p, big = false, compact = false }) {
  if (compact) return (
    <Link to={`/blog/${p.slug}`} className="post-row" style={gameStyle(p.game)}>
      <span className="post-row-dot" /><span><small>{p.kind}{p.game ? ` · ${p.game}` : ""}</small><b>{p.title}</b></span>
    </Link>
  );
  return (
    <Link to={`/blog/${p.slug}`} className={big ? "post-card big" : "post-card"} style={gameStyle(p.game)}>
      <PostCover p={p} size={big ? "lg" : "md"} />
      <div className="post-text">
        <span className="post-meta">{p.game ? <GameName game={p.game} size={14} /> : "EGS"}{p.date && <span>{day(p.date)}</span>}{p.read && <span><Clock size={12} /> {p.read} min</span>}</span>
        <h3>{p.title}</h3>
        <p>{p.excerpt}</p>
        <span className="read-more">Read <ArrowRight size={15} /></span>
      </div>
    </Link>
  );
}

export default function BlogPage() {
  const [posts, setPosts] = useState(null);
  const [game, setGame] = useState("");
  const [kind, setKind] = useState("");
  useEffect(() => { loadPosts().then(setPosts); }, []);
  const kinds = useMemo(() => ["", ...new Set((posts || []).map((p) => p.kind))], [posts]);
  const shown = (posts || []).filter((p) => (!game || p.game === game) && (!kind || p.kind === kind));
  const pickLead = shown.find((p) => p.kind === "Recap") || shown.find((p) => p.kind === "Story") || shown[0];
  const lead = pickLead;
  const others = shown.filter((p) => p !== lead);
  const side = others.slice(0, 4);
  const rest = others.slice(4);
  return (
    <div className="form-stack" style={{ gap: 20 }}>
      <header className="page-head">
        <span className="kicker">The EGS blog</span>
        <h1 className="page-title">News, guides and match recaps</h1>
        <p className="muted">Written guides for every game, plus recaps and previews that EGS writes from real tournament results.</p>
      </header>
      <div className="row-gap" role="group" aria-label="Filter posts">
        {kinds.map((k) => <button key={k} type="button" className={kind === k ? "chip active" : "chip"} onClick={() => setKind(k)}>{k || "All posts"}</button>)}
        <select className="select" style={{ width: 190, marginLeft: "auto" }} value={game} onChange={(e) => setGame(e.target.value)} aria-label="Game">
          <option value="">All games</option>{GAMES.map((g) => <option key={g}>{g}</option>)}
        </select>
      </div>
      {posts === null && <div className="skeleton t-skel" style={{ height: 260 }} />}
      {posts && shown.length === 0 && <div className="card">No posts for that filter yet.</div>}
      {lead && (
        <div className="blog-top">
          <PostCard p={lead} big />
          <aside className="card blog-latest"><h3>Latest</h3>{side.map((p) => <PostCard key={p.slug} p={p} compact />)}</aside>
        </div>
      )}
      <div className="post-grid">{rest.map((p) => <PostCard key={p.slug} p={p} />)}</div>
    </div>
  );
}
