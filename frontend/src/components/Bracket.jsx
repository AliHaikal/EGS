import React from "react";

const ROUND_NAMES = (total, r) => {
  const left = total - r;
  if (left === 0) return "Final";
  if (left === 1) return "Semi-finals";
  if (left === 2) return "Quarter-finals";
  return `Round ${r}`;
};

function Slot({ p, dead, score, won }) {
  return (
    <div className={`slot ${won ? "won" : ""} ${!p ? "empty" : ""}`}>
      <span className="slot-name">{p ? <>{p.seed ? <i>{p.seed}</i> : null}{p.name}</> : dead ? "—" : "TBD"}</span>
      <b>{score ?? ""}</b>
    </div>
  );
}

export function MatchBox({ m, onClick, selected }) {
  const live = m.status === "LIVE";
  return (
    <div className={`match-box ${m.status.toLowerCase()} ${selected ? "selected" : ""} ${onClick ? "clickable" : ""}`}
      onClick={onClick} data-testid={`match-${m.id}`}>
      <div className="match-meta">
        <span>#{m.match_number}</span>
        {live && <span className="live-dot"><i className="dot dot-live" aria-hidden="true" />LIVE</span>}
        {m.is_bye && <span>BYE</span>}
        {!live && !m.is_bye && m.scheduled_at && (
          <span>{new Date(m.scheduled_at).toLocaleString([], { dateStyle: "short", timeStyle: "short" })}</span>
        )}
      </div>
      <Slot p={m.participant_a} dead={m.slot_a_dead} score={m.score_a} won={m.winner && m.winner.id === m.participant_a?.id} />
      <Slot p={m.participant_b} dead={m.slot_b_dead} score={m.score_b} won={m.winner && m.winner.id === m.participant_b?.id} />
    </div>
  );
}

function Rounds({ rounds, label, onPick, selectedId, nameFor }) {
  if (!rounds?.length) return null;
  return (
    <div>
      {label && <h4 className="bracket-label">{label}</h4>}
      <div className="bracket-scroll">
        <div className="bracket">
          {rounds.map((rd) => (
            <div key={rd.round} className="bracket-col">
              <div className="bracket-round">{nameFor ? nameFor(rounds.length, rd.round) : `Round ${rd.round}`}</div>
              <div className="bracket-matches">
                {rd.matches.map((m) => (
                  <MatchBox key={m.id} m={m} selected={selectedId === m.id}
                    onClick={onPick ? () => onPick(m) : undefined} />
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

/** Winners / losers / grand final / round-robin views (SRS-75, SRS-76, SRS-77, SRS-85). */
export default function Bracket({ data, onPick, selectedId }) {
  if (!data?.generated) return <p className="muted" style={{ margin: 0 }}>The bracket has not been generated yet.</p>;
  return (
    <div className="form-stack" style={{ gap: 22 }}>
      <Rounds rounds={data.winners} label={data.losers.length ? "Winners bracket" : null}
        onPick={onPick} selectedId={selectedId} nameFor={ROUND_NAMES} />
      <Rounds rounds={data.losers} label="Losers bracket" onPick={onPick} selectedId={selectedId} />
      <Rounds rounds={data.grand_final} label="Grand final" onPick={onPick} selectedId={selectedId} />
      <Rounds rounds={data.round_robin} onPick={onPick} selectedId={selectedId} />
    </div>
  );
}
