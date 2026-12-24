"""
OptimaX — розклад ядер: скільки P- і E-ядер, чи є двокристальний X3D — куди Windows ставить гру (розділ «Процесор»).
Що обмежує FPS, міряє «Чому лагає?» (monitor.bottleneck).
"""
from __future__ import annotations


def topology(hw: dict) -> dict:
    """-> {threads, p, e, smt, x3d_dual, hybrid} для показу «куди Windows ставить гру»."""
    import hardware as H
    cpus = H.irq_cpus()
    p = sum(1 for c in cpus if c.get("kind") in ("P", ""))
    e = sum(1 for c in cpus if c.get("kind") == "E")
    threads = int(hw.get("threads") or 0) or len(cpus)
    return dict(threads=threads, p=p or int(hw.get("p_cores") or hw.get("cores") or 0),
                e=e or int(hw.get("e_cores") or 0), hybrid=bool(e or hw.get("hybrid")),
                x3d_dual=bool(hw.get("x3d_dual")), x3d=bool(hw.get("x3d")), smt=threads > (p + e) if (p + e) else False)
