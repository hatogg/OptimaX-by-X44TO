"""7.4 (аудит перед випуском): миші ATK — відкат лише для тієї самої миші, зміна лише з придатним знімком,
скан і зміна — по черзі (HID_LOCK). Друкує «RESULT {json}»."""
import json
import os
import sys

sys.argv = ["x", "--dry-run", "--lang=en"]
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import optimax_path  # noqa: E402,F401  (7.5.3: папки модулів)
sys.path.insert(0, os.path.join(ROOT, "tests", "scripts"))

import engine as E  # noqa: E402

E.IS_WIN = False
import mice as MC  # noqa: E402
import mouse_atk as ATK  # noqa: E402
from atk_fake import FakeAtk, Opened  # noqa: E402

out = {}


def log(*_a):
    pass


def mouse(fake, pid):
    st = ATK.Atk(fake, ATK.VID, pid).status()
    return dict(key=f"373b:{pid:04x}", kind="mouse", name=st["name"] or "ATK", vendor="ATK", vid=ATK.VID, pid=pid,
                dpi=st["dpi"], hz=st["hz"], source="atk", dpis=st["dpis"], rates=st["rates"] if st["hz"] else [])


# 1) невідомий код частоти — знімок непридатний для відкату: нічого не змінюємо, чесно «не вдалося»
bad = FakeAtk(hz_code=0x80, stages=((800, 800), (1600, 1600)))
MC.open_device = Opened(bad)
m1 = mouse(bad, 0x1014)
r1 = MC.apply_change(m1, log, dpi=1200)
out["bad_ok"], out["bad_fail"] = r1.get("ok"), r1.get("fail")
out["bad_journal"] = E.JOURNAL.get(MC.tweak_id(m1)) is not None
out["bad_dpi"] = ATK.Atk(bad, ATK.VID, 0x1014).dpi()

# 2) на тому самому приймачі вже інша миша — відкат відмовляє й нічого не пише в її пам'ять
PID = 0x101A
a = FakeAtk(cidmid=(1, 52), sensor="PAW3955Master", stages=((800, 800), (1600, 1600)))
op = Opened(a, pid=PID)
MC.open_device = op
m2 = mouse(a, PID)
r2 = MC.apply_change(m2, log, dpi=1200)
out["a_ok"] = r2.get("ok")
rec = E.JOURNAL.get(MC.tweak_id(m2))["undo"][0]
out["rec_has_id"] = rec.get("cm") == "1,52" and rec.get("s") == "PAW3955Master"
out["rec_valid"] = E.valid_undo(rec)
b = FakeAtk(cidmid=(1, 8), sensor="PAW3950Ultra", stages=((400, 400), (3200, 3200)))
op.fake = b
u = E.undo_ids([MC.tweak_id(m2)], log)
out["swap_undone"], out["swap_partial"] = u.get("undone"), u.get("partial")
out["swap_writes"] = len(b.writes)
out["swap_kept"] = E.JOURNAL.get(MC.tweak_id(m2)) is not None
# 2б) зміна на іншій миші при знімку першої в журналі — теж відмова
r2b = MC.apply_change(dict(m2, dpi=400), log, dpi=800)
out["swap_change_ok"], out["swap_change_writes"] = r2b.get("ok"), len(b.writes)
# 2в) повернули ту саму мишу — відкат проходить
op.fake = a
u = E.undo_ids([MC.tweak_id(m2)], log)
out["back_undone"], out["back_dpi"] = u.get("undone"), ATK.Atk(a, ATK.VID, PID).dpi()


# 3) скан і зміна беруть HID_LOCK
class Rec:
    def __init__(self):
        self.n = 0

    def __enter__(self):
        self.n += 1

    def __exit__(self, *_a):
        return False


lock = Rec()
MC.HID_LOCK = lock
op.fake = a
MC.apply_change(mouse(a, PID), log, dpi=1600)
out["change_locked"] = lock.n
E.IS_WIN = True
MC._scan_windows = lambda: {"mice": [], "keyboards": []}
MC.has_battery = lambda: False
MC.scan_all()
E.IS_WIN = False
out["scan_locked"] = lock.n
print("RESULT " + json.dumps(out))
