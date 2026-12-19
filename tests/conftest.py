"""7.5.3: модулі програми лежать у папках — _util додає їх у sys.path ще до збору тестів."""
import _util  # noqa: F401

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _gpu_stock_isolated(tmp_path, monkeypatch):
    """Аудит 7.8: захищена копія заводських значень відеокарти (gputune.STOCK_FILE) — своя в кожного тесту, інакше
    знімок демо-карти з одного тесту ставав би «заводським» для наступного."""
    import gputune as GT
    monkeypatch.setattr(GT, "_stock_path", lambda: str(tmp_path / GT.STOCK_FILE))
