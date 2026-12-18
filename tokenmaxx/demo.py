"""Fictional, deterministic workloads. No model or network calls."""

from datetime import timedelta
from random import Random

from .codex import opaque


def fixtures(stop, seed=700):
    rng = Random(seed)
    rows, cases = [], []
    for track, entries in [
        (
            "Models",
            [("Atlas", 96, 480, 480), ("Iris", 98, 395, 320), ("Cedar", 89, 360, 180)],
        ),
        (
            "Workflows",
            [
                ("Direct", 96, 480, 480),
                ("Parallel review", 98, 402, 294),
                ("Targeted review", 97, 428, 350),
                ("Single pass", 94, 369, 200),
            ],
        ),
    ]:
        for name, correct, latency, cents in entries:
            for i in range(100):
                sid = opaque(track + name + str(i))
                at = (stop - timedelta(days=rng.randrange(7))).replace(
                    hour=rng.randrange(9, 21), minute=rng.randrange(60)
                )
                seconds = latency + i - 89
                cases.append(
                    (track, name, i + 1, int(i < correct), seconds, cents, sid)
                )
                for j in range(2 if name == "Parallel review" else 1):
                    n = rng.randrange(15000, 80000)
                    c = int(n * rng.uniform(0.54, 0.91))
                    o = rng.randrange(500, 3200)
                    model = (
                        name
                        if track == "Models"
                        else ("Iris" if j or name == "Single pass" else "Atlas")
                    )
                    rows.append(
                        (
                            sid,
                            at.isoformat(timespec="seconds"),
                            model,
                            n,
                            c,
                            o,
                            0,
                            0,
                            n + o,
                            "demo",
                        )
                    )
    return rows, cases
