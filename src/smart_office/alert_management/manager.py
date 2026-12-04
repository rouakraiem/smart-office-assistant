"""Gestion des alertes : delai minimal entre notifications et historique."""
from __future__ import annotations

from ..common.config import AlertConfig
from ..common.types import Alert, Recommendation


class AlertManager:
    """Une instance par session. Une alerte est emise a l'activation d'une regle, puis
    de nouveau seulement apres `cooldown` si elle reste active. Quand la condition
    disparait, la regle est reinitialisee et pourra alerter a nouveau."""

    def __init__(self, cfg: AlertConfig) -> None:
        self._cfg = cfg
        self._last: dict[tuple[int, str], float] = {}
        self._next_id = 1
        self.history: list[Alert] = []

    def submit(self, t: float, track_id: int, active: list[Recommendation]) -> list[Alert]:
        active_keys = {(track_id, r.rule_id) for r in active}
        for key in [k for k in self._last if k[0] == track_id and k not in active_keys]:
            del self._last[key]

        emitted: list[Alert] = []
        for rec in active:
            key = (track_id, rec.rule_id)
            cooldown = (self._cfg.break_cooldown_seconds if rec.category == "break"
                        else self._cfg.cooldown_seconds)
            last = self._last.get(key)
            if last is None or t - last >= cooldown:
                alert = Alert(self._next_id, t, track_id, rec.rule_id, rec.category,
                              rec.severity, rec.title, rec.message)
                self._next_id += 1
                self._last[key] = t
                self.history.append(alert)
                emitted.append(alert)
        return emitted

    def forget(self, track_id: int) -> None:
        for key in [k for k in self._last if k[0] == track_id]:
            del self._last[key]
