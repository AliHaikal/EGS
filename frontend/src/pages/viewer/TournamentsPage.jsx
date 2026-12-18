import Loader, { Skeleton } from "../../components/Loader";
import { useSearchParams } from "react-router-dom";
import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { extractApiErrors } from "../../api/authApi";
import { FORMATS, GAMES, tournamentsApi } from "../../api/coreApi";
import Pagination from "../../components/Pagination";
import TournamentCard from "../../components/TournamentCard";
import { useAuth } from "../../context/AuthContext";

const STATUSES = ["", "UPCOMING", "ONGOING", "COMPLETED", "CANCELLED"];

/** Public tournament list with filters (SRS-49, SRS-50). Viewers need no login (UC-21). */
export default function TournamentsPage() {
  const { user } = useAuth();
  const [items, setItems] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [params] = useSearchParams();
  const [filters, setFilters] = useState({ search: params.get("search") || "", game: "", format: "", event_type: "", status: "", date_from: "", date_to: "" });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = { page };
      Object.entries(filters).forEach(([k, v]) => v && (params[k] = v));
      const data = await tournamentsApi.list(params);
      setItems(data.results);
      setCount(data.count);
      setError("");
    } catch (e) {
      setError(extractApiErrors(e).general);
    } finally {
      setLoading(false);
    }
  }, [page, filters]);

  useEffect(() => { load(); }, [load]);

  const set = (k) => (e) => { setPage(1); setFilters({ ...filters, [k]: e.target.value }); };
  const canCreate = user && ["ORGANIZER", "ADMIN"].includes(user.role);

  return (
    <div>
      <div className="row-gap" style={{ justifyContent: "space-between" }}>
        <h1 className="page-title" style={{ margin: 0 }}>Tournaments</h1>
        {canCreate && <Link to="/organizer/tournaments/new" className="btn btn-primary">+ Create Tournament</Link>}
      </div>

      <div className="toolbar">
        <input className="input" placeholder="Search by name, game or description" value={filters.search} onChange={set("search")} />
        <select className="select" value={filters.game} onChange={set("game")}>
          <option value="">All games</option>
          {GAMES.map((g) => <option key={g}>{g}</option>)}
        </select>
        <select className="select" value={filters.event_type} onChange={set("event_type")} aria-label="Type">
          <option value="">Tournaments and scrims</option><option value="TOURNAMENT">Tournaments only</option><option value="SCRIM">Scrims only</option>
        </select>
        <select className="select" value={filters.format} onChange={set("format")}>
          <option value="">All formats</option>
          {FORMATS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
        </select>
        <input className="input" style={{ maxWidth: 160 }} type="date" title="Starts from" value={filters.date_from} onChange={set("date_from")} />
        <input className="input" style={{ maxWidth: 160 }} type="date" title="Starts until" value={filters.date_to} onChange={set("date_to")} />
      </div>
      <div className="chips">
        {STATUSES.map((s) => (
          <button key={s || "all"} className={filters.status === s ? "chip active" : "chip"}
            onClick={() => { setPage(1); setFilters({ ...filters, status: s }); }}>
            {s || "All"}
          </button>
        ))}
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {loading ? <div className="cards" aria-busy="true">{[1, 2, 3, 4, 5, 6].map((i) => <div key={i} className="card t-skel"><Skeleton h={70} /><div className="t-body"><Skeleton h={24} w="70%" /><Skeleton h={14} w="45%" /><Skeleton h={16} w="60%" /></div></div>)}</div> : items.length === 0 ? (
        <div className="card muted">No tournaments match your filters.</div>
      ) : (
        <div className="cards">{items.map((t) => <TournamentCard key={t.id} t={t} />)}</div>
      )}
      <Pagination page={page} count={count} onChange={setPage} />
    </div>
  );
}
