"""Demo en ligne de commande du pipeline Computer Vision (sans backend ni UI).

Exemples :
    python scripts/run_cli_demo.py --source data/office.mp4 --output outputs/annotated.mp4
    python scripts/run_cli_demo.py --source 0 --show
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from smart_office.common.config import load_config  # noqa: E402
from smart_office.common.errors import SmartOfficeError  # noqa: E402
from smart_office.pipeline.analysis import SessionAnalyzer  # noqa: E402
from smart_office.pipeline.orchestrator import PostureSummary, VisionPipeline  # noqa: E402
from smart_office.video_processing.annotator import annotate  # noqa: E402
from smart_office.video_processing.sources import VideoSource  # noqa: E402


def parse_source(value: str):
    return int(value) if value.isdigit() else value


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", required=True, help="chemin de video ou index webcam (ex: 0)")
    ap.add_argument("--config", default=None, help="fichier YAML (defaut: config/default.yaml)")
    ap.add_argument("--output", default=None, help="video annotee en sortie (.mp4)")
    ap.add_argument("--show", action="store_true", help="afficher la fenetre (q pour quitter)")
    ap.add_argument("--max-frames", type=int, default=0, help="limite de frames (0 = toutes)")
    ap.add_argument("--no-pose", action="store_true", help="detection + tracking seulement")
    args = ap.parse_args()

    pipeline = None
    writer = None
    try:
        cfg = load_config(args.config)
        with VideoSource(parse_source(args.source), cfg.video.max_width,
                         cfg.video.webcam_fallback_fps) as src:
            pipeline = VisionPipeline(cfg, src.fps, enable_pose=not args.no_pose)
            if args.output:
                Path(args.output).parent.mkdir(parents=True, exist_ok=True)
                writer = cv2.VideoWriter(args.output, cv2.VideoWriter_fourcc(*"mp4v"),
                                         src.fps, src.size)
            summary = PostureSummary()
            analyzer = SessionAnalyzer(cfg)
            scores: dict = {}
            ids_seen: set[int] = set()
            n, t_start = 0, time.perf_counter()
            for frame in src:
                result = pipeline.process(frame)
                summary.add(result)
                live = analyzer.update(result)
                scores = {p.track_id: p.score for p in live.persons}
                for al in live.new_alerts:
                    print(f"[ALERTE {al.severity.upper()}] t={al.t:.0f}s ID {al.track_id} : {al.title} - {al.message}")
                ids_seen.update(t.track.track_id for t in result.tracks)
                if writer or args.show:
                    vis = annotate(frame.image, result, pipeline.track_store, cfg.pose.min_visibility, scores)
                    if writer:
                        writer.write(vis)
                    if args.show:
                        cv2.imshow("Smart Office Assistant", vis)
                        if cv2.waitKey(1) & 0xFF == ord("q"):
                            break
                n += 1
                if args.max_frames and n >= args.max_frames:
                    break
            elapsed = max(time.perf_counter() - t_start, 1e-6)

        print(f"\n{n} frames traitees en {elapsed:.1f}s ({n / elapsed:.1f} FPS)")
        print(f"Personnes suivies (IDs) : {sorted(ids_seen) or 'aucune'}")
        for tid, per_label in sorted(summary.seconds.items()):
            parts = ", ".join(f"{k}={v:.1f}s" for k, v in per_label.items())
            print(f"  ID {tid}: {parts}")
        report = analyzer.finalize()
        score = "n/a" if report.avg_score is None else f"{report.avg_score}/100"
        print(f"\nScore ergonomique moyen : {score} | alertes : {report.alert_count} | "
              f"assis : {report.sitting_s:.0f}s | immobile : {report.idle_s:.0f}s")
        if args.output:
            print(f"Video annotee : {args.output}")
        return 0
    except SmartOfficeError as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 2
    finally:
        if writer:
            writer.release()
        if pipeline:
            pipeline.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    sys.exit(main())
