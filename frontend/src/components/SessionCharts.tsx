import { useMemo, useState } from "react";
import { STATE_LABELS, fmtDuration, POSTURE_LABELS } from "../format";
import type { PostureLabel, SessionDetail } from "../types";
import { MotionChart, PostureDonut, PostureTimeline, ScoreTimeline } from "./charts";
import { Card, StatCard } from "./ui";
import { Armchair, Footprints, Hourglass, Timer, Zap } from "lucide-react";

/** Analyse d'activite d'une session : durees, graphiques et historique des changements. */
export default function SessionCharts({ detail }: { detail: SessionDetail }) {
  const [trackId, setTrackId] = useState<number | null>(null);
  const person = detail.persons.find((p) => p.track_id === trackId) ?? detail.persons[0];
  const timeline = useMemo(() => detail.timeline.filter((p) => p.track_id === person?.track_id), [detail, person]);
  const events = useMemo(() => detail.events.filter((e) => e.track_id === person?.track_id), [detail, person]);

  if (!person) return <Card><div className="muted">Aucune personne détectée pendant cette session.</div></Card>;

  const name = (kind: string, v: string) =>
    kind === "posture" ? POSTURE_LABELS[v as PostureLabel] ?? v : STATE_LABELS[v] ?? v;

  return (
    <>
      {detail.persons.length > 1 && (
        <div className="row">
          <span className="muted">Personne :</span>
          <select style={{ width: "auto" }} value={person.track_id} onChange={(e) => setTrackId(Number(e.target.value))}>
            {detail.persons.map((p) => <option key={p.track_id} value={p.track_id}>#{p.track_id}</option>)}
          </select>
        </div>
      )}
      <div className="grid stats">
        <StatCard icon={<Armchair size={20} />} label="Temps en position assise" value={fmtDuration(person.sitting_s)} />
        <StatCard icon={<Footprints size={20} />} label="Temps debout" value={fmtDuration(person.standing_s)} />
        <StatCard icon={<Hourglass size={20} />} label="Faible mouvement prolongé" value={fmtDuration(person.idle_s)}
          hint="Indicateur à surveiller" />
        <StatCard icon={<Zap size={20} />} label="Temps actif" value={fmtDuration(person.active_s)} />
        <StatCard icon={<Timer size={20} />} label="Assis continu max" value={fmtDuration(person.max_continuous_sitting_s)} />
      </div>
      <div className="grid two">
        <Card title="Posture au fil du temps"><PostureTimeline timeline={timeline} /></Card>
        <Card title="Répartition des postures"><PostureDonut seconds={person.label_seconds} /></Card>
        <Card title="Score ergonomique"><ScoreTimeline timeline={timeline} /></Card>
        <Card title="Amplitude de mouvement"><MotionChart timeline={timeline} /></Card>
      </div>
      <Card title="Historique des changements">
        {events.length === 0 ? <div className="muted small">Aucun changement de posture ou de position enregistré.</div> : (
          <div className="table-wrap scroll"><table>
            <thead><tr><th>Temps</th><th>Type</th><th>Changement</th></tr></thead>
            <tbody>
              {events.map((e, i) => (
                <tr key={i}>
                  <td>{fmtDuration(e.t)}</td>
                  <td>{e.kind === "posture" ? "Posture" : "Position"}</td>
                  <td>{name(e.kind, e.from_value)} → <b>{name(e.kind, e.to_value)}</b></td>
                </tr>
              ))}
            </tbody>
          </table></div>
        )}
      </Card>
    </>
  );
}
