"""7.4: виправлення за аудитом перед випуском 7.4.0-beta.1 — кожен знайдений сценарій як тест."""
from _util import run_script, tail


def test_mice_atk_rollback_only_same_mouse_and_valid_snapshot():
    code, out, r = run_script("audit740_mice.py")
    assert code == 0 and r, tail(out)
    # непридатний знімок — миша не змінена, «не вдалося», у журналі нічого
    assert (r["bad_ok"], r["bad_fail"], r["bad_journal"], r["bad_dpi"]) == (0, 1, False, 800), r
    # знімок знає, яка це миша
    assert r["a_ok"] == 1 and r["rec_has_id"] and r["rec_valid"], r
    # інша миша на приймачі: відкат і зміна відмовляють, у її пам'ять — жодного запису, запис лишається
    assert (r["swap_undone"], r["swap_partial"], r["swap_writes"], r["swap_kept"]) == (0, 1, 0, True), r
    assert (r["swap_change_ok"], r["swap_change_writes"]) == (0, 0), r
    # та сама миша повернулася — відкат проходить
    assert (r["back_undone"], r["back_dpi"]) == (1, 800), r
    # скан і зміна — по черзі
    assert r["change_locked"] >= 1 and r["scan_locked"] > r["change_locked"], r
