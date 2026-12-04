"""Verifie le comportement de ByteTrack (continuite d'ID) sur des boites de geometrie connue."""
from smart_office.common.config import TrackingConfig
from smart_office.common.types import BBox, Detection
from smart_office.person_tracking.bytetrack_tracker import ByteTrackTracker, TrackStore


def det(x, y, w=100, h=250, c=0.9):
    return Detection(BBox(x, y, x + w, y + h), c)


def run(frames, cfg=None):
    tr = ByteTrackTracker(cfg or TrackingConfig(minimum_consecutive_frames=1), fps=30)
    return [tr.update(f) for f in frames]


def test_ids_stay_stable_for_two_moving_people():
    frames = [[det(100 + 3 * i, 100), det(500 - 3 * i, 120)] for i in range(40)]
    out = run(frames)
    ids_left = {t.track_id for f in out[5:] for t in f if t.bbox.center[0] < 300}
    ids_right = {t.track_id for f in out[5:] for t in f if t.bbox.center[0] > 300}
    assert len(ids_left) == 1 and len(ids_right) == 1 and ids_left != ids_right


def test_id_survives_short_occlusion():
    frames = [[det(100 + 2 * i, 100)] for i in range(15)] + [[]] * 5 + \
             [[det(100 + 2 * i, 100)] for i in range(20, 35)]
    out = run(frames)
    ids = {t.track_id for f in out for t in f}
    assert len(ids) == 1


def test_no_detection_returns_no_tracks():
    assert run([[]])[0] == []


def test_track_store_trail_and_purge():
    store = TrackStore(trail_length=3, max_idle_seconds=1.0)
    from smart_office.common.types import Track
    for i in range(5):
        store.update([Track(1, BBox(i, 0, i + 10, 10), 0.9)], i * 0.1)
    assert len(store.trail(1)) == 3
    assert store.update([], 5.0) == [1]
    assert store.trail(1) == []
