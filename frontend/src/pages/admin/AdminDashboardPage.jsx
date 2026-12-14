import React, { useCallback, useEffect, useState } from "react";
import { extractApiErrors, usersApi } from "../../api/authApi";
import ChangePasswordCard from "../../components/ChangePasswordCard";
import AdminOverview from "../../components/AdminOverview";
import PlayersManager from "../../components/PlayersManager";
import { useAuth } from "../../context/AuthContext";

/**
 * Admin Dashboard: user management (add, search, filter, paginate, update, block) + password settings.
 * References: SRS-01..SRS-19, UC-01..UC-05.
 */
function UserManagement() {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState({ search: "", role: "", status: "" });
  const [loading, setLoading] = useState(true);
  const [banner, setBanner] = useState({ error: "", success: "" });

  const [newUser, setNewUser] = useState({
    full_name: "",
    username: "",
    email: "",
    password: "",
    role: "PLAYER",
    contact_number: "",
  });
  const [createErrors, setCreateErrors] = useState({});

  const [editingUser, setEditingUser] = useState(null);
  const [editError, setEditError] = useState("");
  const [blockTarget, setBlockTarget] = useState(null);

  const loadUsers = useCallback(async () => {
    setLoading(true);
    try {
      const params = { page };
      if (filters.search.trim()) params.search = filters.search.trim();
      if (filters.role) params.role = filters.role;
      if (filters.status) params.status = filters.status;
      const data = await usersApi.list(params);
      setUsers(data.results || []);
      setCount(data.count || 0);
    } catch (err) {
      setBanner({ error: extractApiErrors(err).general, success: "" });
    } finally {
      setLoading(false);
    }
  }, [page, filters]);

  useEffect(() => {
    loadUsers();
  }, [loadUsers]);

  const handleCreateUser = async (e) => {
    e.preventDefault();
    setCreateErrors({});
    setBanner({ error: "", success: "" });
    try {
      const res = await usersApi.create(newUser);
      setBanner({ error: "", success: res.message });
      setNewUser({
        full_name: "",
        username: "",
        email: "",
        password: "",
        role: "PLAYER",
        contact_number: "",
      });
      loadUsers();
    } catch (err) {
      const parsed = extractApiErrors(err);
      setCreateErrors(parsed.fields);
      setBanner({ error: parsed.general, success: "" });
    }
  };

  const handleSaveEdit = async (e) => {
    e.preventDefault();
    setEditError("");
    try {
      const res = await usersApi.update(editingUser.id, {
        full_name: editingUser.full_name,
        email: editingUser.email,
        role: editingUser.role,
        contact_number: editingUser.contact_number,
      });
      setBanner({ error: "", success: res.message });
      setEditingUser(null);
      loadUsers();
    } catch (err) {
      setEditError(extractApiErrors(err).general);
    }
  };

  const handleConfirmBlock = async () => {
    if (!blockTarget) return;
    const action = blockTarget.status === "BLOCKED" ? "unblock" : "block";
    try {
      const res = await usersApi.block(blockTarget.id, action);
      setBanner({ error: "", success: res.message });
      setBlockTarget(null);
      loadUsers();
    } catch (err) {
      setBanner({ error: extractApiErrors(err).general, success: "" });
      setBlockTarget(null);
    }
  };

  return (
    <div className="form-stack" style={{ gap: 22 }}>
      <div className="card">
        <h1 className="page-title">Admin Control Panel — User Management</h1>
        <p className="muted" style={{ marginBottom: 0 }}>
          Manage EGS accounts, roles, and access status (SRS-01..SRS-19).
        </p>
      </div>

      {banner.error && <div className="alert alert-error">{banner.error}</div>}
      {banner.success && <div className="alert alert-success">{banner.success}</div>}

      <div className="grid-2">
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Add New User (SRS-01)</h3>
          <form onSubmit={handleCreateUser} className="form-stack">
            <input
              className="input"
              placeholder="Full Name"
              value={newUser.full_name}
              onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })}
              required
            />
            {createErrors.full_name && <span className="field-error">{createErrors.full_name}</span>}

            <input
              className="input"
              placeholder="Username"
              value={newUser.username}
              onChange={(e) => setNewUser({ ...newUser, username: e.target.value })}
              required
            />
            {createErrors.username && <span className="field-error">{createErrors.username}</span>}

            <input
              type="email"
              className="input"
              placeholder="Email Address"
              value={newUser.email}
              onChange={(e) => setNewUser({ ...newUser, email: e.target.value })}
              required
            />
            {createErrors.email && <span className="field-error">{createErrors.email}</span>}

            <input
              className="input"
              placeholder="Contact Number"
              value={newUser.contact_number}
              onChange={(e) => setNewUser({ ...newUser, contact_number: e.target.value })}
              required
            />
            {createErrors.contact_number && (
              <span className="field-error">{createErrors.contact_number}</span>
            )}

            <select
              className="select"
              value={newUser.role}
              onChange={(e) => setNewUser({ ...newUser, role: e.target.value })}
            >
              <option value="PLAYER">Player</option>
              <option value="ORGANIZER">Organizer</option>
              <option value="VIEWER">Viewer</option>
              <option value="ADMIN">Admin</option>
            </select>

            <input
              type="password"
              className="input"
              placeholder="Initial Password (8+ chars, letters & numbers)"
              value={newUser.password}
              onChange={(e) => setNewUser({ ...newUser, password: e.target.value })}
              required
            />
            {createErrors.password && <span className="field-error">{createErrors.password}</span>}

            <button type="submit" className="btn btn-primary">
              Create User
            </button>
          </form>
        </div>

        <ChangePasswordCard />
      </div>

      <div className="card">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            flexWrap: "wrap",
            gap: 12,
            marginBottom: 14,
          }}
        >
          <h3 style={{ margin: 0 }}>Registered Users ({count})</h3>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <input
              className="input"
              style={{ width: 200 }}
              placeholder="Search name, username, email"
              value={filters.search}
              onChange={(e) => {
                setPage(1);
                setFilters({ ...filters, search: e.target.value });
              }}
            />
            <select
              className="select"
              style={{ width: 140 }}
              value={filters.role}
              onChange={(e) => {
                setPage(1);
                setFilters({ ...filters, role: e.target.value });
              }}
            >
              <option value="">All Roles</option>
              <option value="ADMIN">Admin</option>
              <option value="ORGANIZER">Organizer</option>
              <option value="PLAYER">Player</option>
              <option value="VIEWER">Viewer</option>
            </select>
            <select
              className="select"
              style={{ width: 140 }}
              value={filters.status}
              onChange={(e) => {
                setPage(1);
                setFilters({ ...filters, status: e.target.value });
              }}
            >
              <option value="">All Statuses</option>
              <option value="ACTIVE">Active</option>
              <option value="BLOCKED">Blocked</option>
            </select>
          </div>
        </div>

        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Username</th>
                <th>Email</th>
                <th>Role</th>
                <th>Contact</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={7} className="muted">
                    Loading users...
                  </td>
                </tr>
              ) : users.length === 0 ? (
                <tr>
                  <td colSpan={7} className="muted">
                    No Results Found.
                  </td>
                </tr>
              ) : (
                users.map((u) => (
                  <tr key={u.id}>
                    <td>{u.full_name}</td>
                    <td>{u.username}</td>
                    <td>{u.email}</td>
                    <td>
                      <span className="badge badge-role">{u.role}</span>
                    </td>
                    <td>{u.contact_number || "—"}</td>
                    <td>
                      <span
                        className={`badge ${
                          u.status === "BLOCKED" ? "badge-blocked" : "badge-active"
                        }`}
                      >
                        {u.status}
                      </span>
                    </td>
                    <td style={{ display: "flex", gap: 6 }}>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => {
                          setEditError("");
                          setEditingUser({ ...u });
                        }}
                      >
                        Edit
                      </button>
                      {u.id !== currentUser?.id && (
                        <button
                          type="button"
                          className="btn btn-danger btn-sm"
                          onClick={() => setBlockTarget(u)}
                        >
                          {u.status === "BLOCKED" ? "Unblock" : "Block"}
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div style={{ display: "flex", justifyContent: "flex-end", gap: 8, marginTop: 12 }}>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
          >
            Previous
          </button>
          <span className="muted" style={{ alignSelf: "center", fontSize: "0.85rem" }}>
            Page {page}
          </span>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={page * 10 >= count}
            onClick={() => setPage((p) => p + 1)}
          >
            Next
          </button>
        </div>
      </div>

      {/* Edit User Modal (SRS-08..11) */}
      {editingUser && (
        <div className="modal-backdrop">
          <div className="modal-card">
            <h3 style={{ marginTop: 0 }}>Update User: {editingUser.username}</h3>
            {editError && <div className="alert alert-error">{editError}</div>}
            <form onSubmit={handleSaveEdit} className="form-stack">
              <input
                className="input"
                value={editingUser.full_name}
                onChange={(e) => setEditingUser({ ...editingUser, full_name: e.target.value })}
                required
              />
              <input
                type="email"
                className="input"
                value={editingUser.email}
                onChange={(e) => setEditingUser({ ...editingUser, email: e.target.value })}
                required
              />
              <input
                className="input"
                value={editingUser.contact_number || ""}
                onChange={(e) =>
                  setEditingUser({ ...editingUser, contact_number: e.target.value })
                }
              />
              <select
                className="select"
                value={editingUser.role}
                onChange={(e) => setEditingUser({ ...editingUser, role: e.target.value })}
              >
                <option value="PLAYER">Player</option>
                <option value="ORGANIZER">Organizer</option>
                <option value="VIEWER">Viewer</option>
                <option value="ADMIN">Admin</option>
              </select>
              <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setEditingUser(null)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Save Changes
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Confirmation Prompt before Block/Unblock (SRS-13) */}
      {blockTarget && (
        <div className="modal-backdrop">
          <div className="modal-card">
            <h3 style={{ marginTop: 0 }}>
              Confirm {blockTarget.status === "BLOCKED" ? "Unblock" : "Block"} User
            </h3>
            <p className="muted">
              Are you sure you want to{" "}
              {blockTarget.status === "BLOCKED" ? "unblock" : "block"}{" "}
              <strong>{blockTarget.username}</strong>?{" "}
              {blockTarget.status !== "BLOCKED" &&
                "Blocked users are immediately denied login and API access."}
            </p>
            <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setBlockTarget(null)}
              >
                Cancel
              </button>
              <button type="button" className="btn btn-danger" onClick={handleConfirmBlock}>
                Confirm
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}


/** Admin home: overview, user management, players, reports (SRS-01..SRS-35, SRS-52..SRS-61). */
export default function AdminDashboardPage() {
  const [tab, setTab] = useState("overview");
  return (
    <div className="form-stack" style={{ gap: 16 }}>
      <h1 className="page-title" style={{ margin: 0 }}>Admin dashboard</h1>
      <div className="tabs" role="tablist">
        {[["overview", "Overview"], ["users", "Users"], ["players", "Players"]].map(([k, l]) => (
          <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? "tab active" : "tab"} onClick={() => setTab(k)}>{l}</button>))}
        <a className="tab" href="/notifications">Reports</a>
      </div>
      {tab === "overview" && <AdminOverview />}
      {tab === "users" && <UserManagement />}
      {tab === "players" && <PlayersManager />}
    </div>
  );
}
