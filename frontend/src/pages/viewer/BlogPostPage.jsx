import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Clock } from "lucide-react";
import { archiveApi, money, tournamentsApi } from "../../api/coreApi";
import { GameMark, GameName, gameStyle } from "../../components/GameArt";
import { bySlug } from "../../content/blog";
import { PostCard, PostCover, loadPosts } from "./BlogPage";
import { usePageMeta } from "../../components/PageMeta";

const day = (iso) => (iso ? new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" }) : "");
const ord = (n) => `${n}${["th", "st", "nd", "rd"][(n % 100 > 10 && n % 100 < 14) ? 0 : Math.min(n % 10, 4) % 4] || "th"}`;
const sum = (arr, k) => arr.reduce((a, p) => a + (p[k] || 0), 0);

/** Recap text written from an archived event's real numbers. Nothing is invented: a sentence only appears when its data exists. */
function recapPost(e) {
  const pl = e.placings || [];
  const [a, b, c] = pl;
  const body = [];
  const when = e.event_date ? ` on ${day(e.event_date)}` : "";
  const org = e.organizer_name ? ` organized by ${e.organizer_name}` : "";
  if (a) {
    let line = `${a.team_name} finished first at ${e.name}${org}${when}.`;
    if (a.total_points != null) line += ` They closed the table on ${a.total_points} points`;
    if (a.total_points != null && a.matches) line += ` over ${a.matches} games`;
    if (a.total_points != null) line += ".";
    body.push({ t: "p", v: line });
    const bits = [];
    if (a.wwcd) bits.push(`${a.wwcd} chicken ${a.wwcd === 1 ? "dinner" : "dinners"}`);
    if (a.kill_points != null) bits.push(`${a.kill_points} kill points`);
    if (a.placement_points != null) bits.push(`${a.placement_points} placement points`);
    if (bits.length) body.push({ t: "p", v: `Their total came from ${bits.join(", ")}.` });
  }
  if (a && b) {
    const gap = a.total_points != null && b.total_points != null ? ` ${a.total_points - b.total_points === 0 ? "level on points" : `${a.total_points - b.total_points} points behind`}` : "";
    body.push({ t: "p", v: `${b.team_name} took second${gap ? `, finishing${gap}` : ""}${c ? `, with ${c.team_name} in third` : ""}.` });
  }
  if (e.event_type === "SCRIM") body.push({ t: "p", v: "This was a scrim, a practice event, so no prizes were attached." });
  else if (e.prize_pool) body.push({ t: "p", v: `The prize pool was ${money(e.prize_pool)}.` });
  const awards = e.awards || [];
  if (awards.length) body.push({ t: "p", v: `Awards: ${awards.map((x) => `${x.title}${x.player_name ? `, ${x.player_name}` : ""}${x.team_name ? ` (${x.team_name})` : ""}`).join("; ")}.` });
  const kills = sum(pl, "kill_points");
  if (pl.length > 2 && kills) body.push({ t: "p", v: `Across the top ${pl.length} teams, ${kills} kill points were scored.` });
  body.push({ t: "table", v: pl.slice(0, 8) });
  body.push({ t: "cta", v: { to: `/past-events/${e.id}`, label: "See the full standings" } });
  if (e.organizer_name) body.push({ t: "note", v: `Results provided by ${e.organizer_name}. See all contributing organizers on the Credits page.` });
  return {
    slug: `recap-${e.id}`, kind: "Recap", game: e.game, image: e.image, date: e.event_date, read: 2, big: a?.team_name, sub: "Champion", foot: e.organizer_name,
    facts: [["Champion", a?.team_name], ["Runner-up", b?.team_name], ["Points", a?.total_points], ["MVP", (e.awards || []).find((x) => /mvp/i.test(x.title))?.player_name], ["Prize pool", e.event_type === "SCRIM" ? "Scrim, none" : e.prize_pool && money(e.prize_pool)]], author: "EGS recap (written from the official results)",
    title: a ? `${a.team_name} win ${e.name}` : `${e.name}: final results`,
    excerpt: "", body,
  };
}

function eventPost(t) {
  const body = [];
  const br = t.format === "BATTLE_ROYALE";
  const fmt = t.format.replace(/_/g, " ").toLowerCase();
  if (t.status === "COMPLETED") {
    body.push({ t: "p", v: `${t.name} is finished and its results are locked. Open the event page for the final standings and prizes.` });
  } else if (t.status === "ONGOING") body.push({ t: "p", v: `${t.name} is running right now. Standings update the moment each result is entered.` });
  else body.push({ t: "p", v: `${t.name} is open for registration. It is a ${t.game} ${fmt} event for ${t.participant_type === "TEAM" ? `teams of up to ${t.max_team_size}` : "solo players"}, with room for ${t.max_participants} entries (${t.registered_count} registered so far).` });
  body.push({ t: "h", v: "The format" });
  body.push({ t: "p", v: br ? "This is a points-table event. Each game scores finishing place plus kills, and the team with the most points across all games wins. Tie-breakers are chicken dinners, placement points, kill points, then the last game." : `This is a ${fmt} bracket. Seeds are drawn when registration closes and winners advance automatically as results are entered.` });
  if (t.event_type !== "SCRIM" && Number(t.prize_pool) > 0) body.push({ t: "p", v: `Prize pool: ${money(t.prize_pool)}, split by the payout rules the organizer set.` });
  if (t.event_type === "SCRIM") body.push({ t: "p", v: "This is a scrim: practice only, with no prizes and no effect on rankings." });
  body.push({ t: "h", v: "Key dates" });
  body.push({ t: "ul", v: [`Registration closes: ${day(t.registration_deadline)}`, `Starts: ${day(t.start_date)}`, ...(t.end_date ? [`Ends: ${day(t.end_date)}`] : [])] });
  body.push({ t: "cta", v: { to: `/tournaments/${t.id}`, label: t.status === "UPCOMING" ? "Open the event and register" : "Open the event page" } });
  return { slug: `event-${t.id}`, kind: t.status === "COMPLETED" ? "Report" : t.status === "ONGOING" ? "Live" : "Preview", game: t.game, date: t.start_date, read: 2,
    big: t.event_type === "SCRIM" ? "Scrim" : money(t.prize_pool), sub: t.status === "UPCOMING" ? `${Math.max(t.max_participants - t.registered_count, 0)} slots open` : t.status === "ONGOING" ? "Live now" : "Final report", foot: t.name,
    facts: [["Game", t.game], ["Format", br ? "Points table" : fmt], ["Entries", `${t.registered_count}/${t.max_participants}`], ["Prize pool", t.event_type === "SCRIM" ? "None (scrim)" : money(t.prize_pool)], ["Starts", day(t.start_date)]], author: `${t.organizer_username || "Organizer"} on EGS`, title: t.name, excerpt: "", body };
}

function Body({ blocks }) {
  return blocks.map((b, i) => {
    if (b.t === "h") return <h2 key={i}>{b.v}</h2>;
    if (b.t === "p") return <p key={i}>{b.v}</p>;
    if (b.t === "ul") return <ul key={i}>{b.v.map((x, j) => <li key={j}>{x}</li>)}</ul>;
    if (b.t === "quote") return <blockquote key={i}>{b.v}</blockquote>;
    if (b.t === "note") return <aside key={i} className="note">{b.v}</aside>;
    if (b.t === "cta") return <p key={i}><Link className="btn btn-primary" to={b.v.to}>{b.v.label}</Link></p>;
    if (b.t === "table") return (
      <div key={i} className="table-wrap"><table className="table">
        <thead><tr><th>#</th><th>Team</th>{b.v.some((r) => r.total_points != null) && <th>Points</th>}{b.v.some((r) => r.wwcd != null) && <th>Chicken dinners</th>}</tr></thead>
        <tbody>{b.v.map((r, k) => <tr key={r.id}><td>{k + 1}</td><td>{r.team_name}</td>{b.v.some((x) => x.total_points != null) && <td>{r.total_points ?? "-"}</td>}{b.v.some((x) => x.wwcd != null) && <td>{r.wwcd ?? "-"}</td>}</tr>)}</tbody>
      </table></div>);
    return null;
  });
}

export default function BlogPostPage() {
  const { slug } = useParams();
  const [post, setPost] = useState(undefined);
  const [more, setMore] = useState([]);

  useEffect(() => {
    setPost(undefined);
    window.scrollTo(0, 0);
    const s = bySlug(slug);
    if (s) { setPost(s); return; }
    const [, kind, id] = slug.match(/^(recap|event)-(\d+)$/) || [];
    if (kind === "recap") archiveApi.get(id).then((e) => setPost(recapPost(e))).catch(() => setPost(null));
    else if (kind === "event") {
      tournamentsApi.get(id).then((t) => setPost(eventPost(t))).catch(() => setPost(null));
    } else setPost(null);
  }, [slug]);
  useEffect(() => { loadPosts().then((all) => setMore(all.filter((p) => p.slug !== slug).slice(0, 4))); }, [slug]);

  usePageMeta(post ? post.title : null, post ? (post.excerpt || post.body.find((b) => b.t === "p")?.v || "").slice(0, 160) : null);

  if (post === null) return <div className="card">That article was not found. <Link to="/blog">Back to the blog</Link></div>;
  if (!post) return <div className="skeleton t-skel" style={{ height: 320 }} />;
  return (
    <div className="article-layout">
      <article className="article" style={gameStyle(post.game)}>
        <Link to="/blog" className="muted"><ArrowLeft size={14} style={{ verticalAlign: "-2px" }} /> All posts</Link>
        <h1>{post.title}</h1>
        <p className="byline">
          {post.game && <GameName game={post.game} size={14} />}<span>{post.author}</span>{post.date && <span>{day(post.date)}</span>}{post.read && <span><Clock size={13} /> {post.read} min read</span>}
        </p>
        <PostCover p={post} size="lg" />
        {post.facts && <dl className="facts">{post.facts.filter(([, v]) => v).map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>}
        <div className="prose"><Body blocks={post.body} /></div>
        <div className="article-end"><button type="button" className="btn btn-secondary btn-sm" onClick={() => navigator.clipboard?.writeText(window.location.href)}>Copy link</button><Link to="/blog" className="btn btn-secondary btn-sm">More posts</Link></div>
      </article>
      <aside className="article-side" aria-label="More posts">
        <h3>More to read</h3>
        <div className="card side-card" style={{ padding: 8 }}>
        {more.map((p) => <PostCard key={p.slug} p={p} compact />)}
        </div>
      </aside>
    </div>
  );
}
