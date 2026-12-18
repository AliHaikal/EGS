import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Shield } from "lucide-react";
import { extractApiErrors } from "../../api/authApi";
import { GAMES, teamsApi } from "../../api/coreApi";
import Pagination from "../../components/Pagination";
import StatusBadge from "../../components/StatusBadge";
import { GameName } from "../../components/GameArt";

/** Public team list (SRS-70). */
export default function TeamsPage() {
  const [items, setItems] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState({ search: "", game: "", status: "ACTIVE" });
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const params = { page };
      Object.entries(filters).forEach(([k, v]) => v && (params[k] = v));
      const data = await teamsApi.list(params);
      setItems(data.results); setCount(data.count); setError("");
    } catch (e) { setError(extractApiErrors(e).general); }
  }, [page, filters]);
  useEffect(() => { load(); }, [load]);

  const set = (k) => (e) => { setPage(1); setFilters({ ...filters, [k]: e.target.value }); };

  return (
    <div>
      <h1 className="page-title">Teams</h1>
      <div className="toolbar">
        <input className="input" placeholder="Search teams" value={filters.search} onChange={set("search")} />
        <select className="select" value={filters.game} onChange={set("game")}>
          <option value="">All games</option>{GAMES.map((g) => <option key={g}>{g}</option>)}
        </select>
        <select className="select" value={filters.status} onChange={set("status")}>
          <option value="ACTIVE">Active</option><option value="DISBANDED">Disbanded</option><option value="">All</option>
        </select>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {items.length === 0 ? <div className="card muted">No teams found.</div> : (
        <div className="cards">
          {items.map((t) => (
            <Link key={t.id} to={`/teams/${t.id}`} className="card" style={{ color: "inherit" }}>
              <Shield size={22} color="currentColor" />
              <h3 style={{ margin: "8px 0 4px" }}>{t.name}</h3>
              <p className="muted" style={{ margin: "0 0 8px" }}><GameName game={t.game} /></p>
              <div className="row-gap"><StatusBadge status={t.status} />
                <span className="muted small">👑 {t.captain_username} · {t.member_count} players</span></div>
            </Link>
          ))}
        </div>
      )}
      <Pagination page={page} count={count} onChange={setPage} />
    </div>
  );
}
