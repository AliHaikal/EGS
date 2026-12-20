import apiClient from "./client";

const data = (r) => r.data;

export const tournamentsApi = {
  list: (params) => apiClient.get("/tournaments/", { params }).then(data),
  get: (id) => apiClient.get(`/tournaments/${id}/`).then(data),
  create: (payload) => apiClient.post("/tournaments/", payload).then(data),
  update: (id, payload) => apiClient.patch(`/tournaments/${id}/`, payload).then(data),
  cancel: (id) => apiClient.post(`/tournaments/${id}/cancel/`, { confirm: true }).then(data),
  register: (id, teamId) =>
    apiClient.post(`/tournaments/${id}/register/`, teamId ? { team_id: teamId } : {}).then(data),
  registrations: (id) => apiClient.get(`/tournaments/${id}/registrations/`).then(data),
  waitlist: (id) => apiClient.get(`/tournaments/${id}/waitlist/`).then(data),
  joinWaitlist: (id, teamId) => apiClient.post(`/tournaments/${id}/waitlist/`, teamId ? { team_id: teamId } : {}).then(data),
  leaveWaitlist: (id, teamId) => apiClient.delete(`/tournaments/${id}/waitlist/`, { params: teamId ? { team_id: teamId } : {} }).then(data),
  withdraw: (id, teamId) => apiClient.post(`/tournaments/${id}/withdraw/`, teamId ? { team_id: teamId } : {}).then(data),
  checkIn: (id, teamId) => apiClient.post(`/tournaments/${id}/check-in/`, teamId ? { team_id: teamId } : {}).then(data),
  closeCheckin: (id) => apiClient.post(`/tournaments/${id}/close-checkin/`).then(data),
  duplicate: (id) => apiClient.post(`/tournaments/${id}/duplicate/`).then(data),
};

export const publicPlayerApi = {
  get: (id) => apiClient.get(`/players/${id}/public/`).then(data),
};

export const teamsApi = {
  list: (params) => apiClient.get("/teams/", { params }).then(data),
  get: (id) => apiClient.get(`/teams/${id}/`).then(data),
  create: (payload) => apiClient.post("/teams/", payload).then(data),
  invite: (id, username) => apiClient.post(`/teams/${id}/invite/`, { username }).then(data),
  removeMember: (id, playerId) => apiClient.delete(`/teams/${id}/members/${playerId}/`).then(data),
  disband: (id) => apiClient.post(`/teams/${id}/disband/`).then(data),
  myInvitations: () => apiClient.get("/teams/invitations/mine/").then(data),
  respond: (invId, action) =>
    apiClient.post(`/teams/invitations/${invId}/respond/`, { action }).then(data),
};

export const playersApi = {
  me: () => apiClient.get("/players/me/").then(data),
  updateMe: (payload) => apiClient.patch("/players/me/", payload).then(data),
  list: (params) => apiClient.get("/players/", { params }).then(data),
  register: (payload) => apiClient.post("/players/", payload).then(data),
};

export const GAMES = ["PUBG Mobile", "Free Fire", "Valorant", "COD Mobile", "CS2", "Dota 2"];
export const FORMATS = [
  ["SINGLE_ELIMINATION", "Single Elimination"],
  ["DOUBLE_ELIMINATION", "Double Elimination"],
  ["ROUND_ROBIN", "Round Robin"],
];
FORMATS.push(["BATTLE_ROYALE", "Points table (battle royale)"]);
export const BRACKET_FORMATS = FORMATS.filter(([k]) => k !== "BATTLE_ROYALE");
/** Battle royale games put 16+ teams in one match and rank them by points, so they use a points table, not a bracket. */
export const BR_GAMES = ["PUBG Mobile", "Free Fire"];
export const isBattleRoyale = (game) => BR_GAMES.includes(game);
/** PUBG Mobile esports (PMGC style). Places not listed score 0. */
export const DEFAULT_PLACEMENT_POINTS = { 1: 10, 2: 6, 3: 5, 4: 4, 5: 3, 6: 2, 7: 1, 8: 1 };
export const formatLabel = (v) => FORMATS.find(([k]) => k === v)?.[1] || v;
export const fmtDate = (iso) =>
  iso ? new Date(iso).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : "—";
export const fmtMoney = (v) => `Rs. ${Number(v || 0).toLocaleString()}`;

export const matchesApi = {
  bracket: (tid) => apiClient.get(`/tournaments/${tid}/bracket/`).then(data),
  generate: (tid, force = false) =>
    apiClient.post(`/tournaments/${tid}/generate-bracket/`, { force }).then(data),
  schedule: (id, scheduled_at, duration_minutes) =>
    apiClient.patch(`/matches/${id}/schedule/`, { scheduled_at, duration_minutes }).then(data),
  start: (id) => apiClient.post(`/matches/${id}/start/`).then(data),
  submitResult: (id, payload) => apiClient.post(`/matches/${id}/submit-result/`, payload).then(data),
};

export const leaderboardApi = {
  get: (params) => apiClient.get("/leaderboard/", { params }).then(data),
};

export const prizesApi = {
  get: (tid) => apiClient.get(`/tournaments/${tid}/prizes/`).then(data),
  setRules: (tid, rules) => apiClient.put(`/tournaments/${tid}/prize-rules/`, { rules }).then(data),
};

export const notificationsApi = {
  list: (params) => apiClient.get("/notifications/", { params }).then(data),
  read: (id) => apiClient.post(`/notifications/${id}/read/`).then(data),
  readAll: () => apiClient.post("/notifications/read-all/").then(data),
};

export const reportsApi = {
  list: (params) => apiClient.get("/dispute-reports/", { params }).then(data),
  create: (payload) => apiClient.post("/dispute-reports/", payload).then(data),
  review: (id, payload) => apiClient.patch(`/dispute-reports/${id}/`, payload).then(data),
};

export const streamsApi = {
  list: (params) => apiClient.get("/streams/", { params }).then(data),
  create: (payload) => apiClient.post("/streams/", payload).then(data),
  update: (id, payload) => apiClient.patch(`/streams/${id}/`, payload).then(data),
  remove: (id) => apiClient.delete(`/streams/${id}/`).then(data),
  toggleLive: (id, payload = {}) => apiClient.post(`/streams/${id}/toggle-mock-live/`, payload).then(data),
  refresh: (id) => apiClient.post(`/streams/${id}/refresh/`).then(data),
};

export const adminApi = {
  stats: () => apiClient.get("/admin/stats/").then(data),
};

/** Past events archive (real results from events run outside EGS). Uploads use multipart forms. */
const form = (obj) => {
  const fd = new FormData();
  Object.entries(obj).forEach(([k, v]) => { if (v !== undefined && v !== null && v !== "") fd.append(k, v); });
  return fd;
};
const mp = { headers: { "Content-Type": "multipart/form-data" } };
export const archiveApi = {
  list: (params) => apiClient.get("/archive/events/", { params }).then(data),
  get: (id) => apiClient.get(`/archive/events/${id}/`).then(data),
  create: (v) => apiClient.post("/archive/events/", form(v), mp).then(data),
  update: (id, v) => apiClient.patch(`/archive/events/${id}/`, form(v), mp).then(data),
  remove: (id) => apiClient.delete(`/archive/events/${id}/`),
  addPlacing: (v) => apiClient.post("/archive/placings/", form(v), mp).then(data),
  updatePlacing: (id, v) => apiClient.patch(`/archive/placings/${id}/`, v).then(data),
  removePlacing: (id) => apiClient.delete(`/archive/placings/${id}/`),
  addAward: (v) => apiClient.post("/archive/awards/", form(v), mp).then(data),
  removeAward: (id) => apiClient.delete(`/archive/awards/${id}/`),
  readPosters: (files) => {
    const fd = new FormData(); files.forEach((f) => fd.append("images", f));
    return apiClient.post("/archive/read-poster/", fd, { ...mp, timeout: 120000 }).then(data);
  },
  saveDraft: (draft, cover) => {
    const fd = new FormData(); fd.append("data", JSON.stringify(draft)); if (cover) fd.append("image", cover);
    return apiClient.post("/archive/save-draft/", fd, mp).then(data);
  },
};
export const money = (v) => (v === null || v === undefined || v === "" ? "" : `Rs. ${Number(v).toLocaleString("en-PK")}`);

/** Battle royale points table: games, placements, kills. */
export const royaleApi = {
  get: (tid, day) => apiClient.get(`/tournaments/${tid}/royale/`, { params: day ? { day } : {} }).then(data),
  start: (tid, force = false) => apiClient.post(`/tournaments/${tid}/royale/start/`, { force }).then(data),
  addGame: (tid, body) => apiClient.post(`/tournaments/${tid}/royale/games/`, body).then(data),
  updateGame: (tid, number, body) => apiClient.put(`/tournaments/${tid}/royale/games/${number}/`, body).then(data),
  removeGame: (tid, number) => apiClient.delete(`/tournaments/${tid}/royale/games/${number}/`),
  finish: (tid) => apiClient.post(`/tournaments/${tid}/royale/finish/`, { confirm: true }).then(data),
  saveFinalTable: (tid, body) => apiClient.post(`/tournaments/${tid}/royale/final-table/`, body).then(data),
  removeFinalTable: (tid) => apiClient.delete(`/tournaments/${tid}/royale/final-table/`),
};
/** Points a team earns in one game: placement points from the table plus kills x points per kill. */
export const gamePoints = (table, killPoints, place, kills) =>
  (Number(table?.[String(place)]) || 0) + (Number(kills) || 0) * (Number(killPoints) || 0);
