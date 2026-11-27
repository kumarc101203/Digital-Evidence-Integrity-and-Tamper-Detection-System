import pytest

from b1evidence.config import B1Error
from b1evidence.tamper import scenarios as sc


def test_guard_refuses_original_root(case_root):
    for fn in sc.APPLY.values():
        with pytest.raises(B1Error):
            fn(case_root, "E1__a.txt")
    assert (case_root / "evidence_original_readonly" / "E1__a.txt").is_file()


def test_disposable_copy_has_no_private_key(case_root, tmp_path):
    work = sc.make_disposable(case_root, tmp_path / "w")
    assert not list(work.rglob("*.key.pem"))


def test_restore_after_rename(case_root, tmp_path):
    work = sc.make_disposable(case_root, tmp_path / "w")
    sc.rename(work, "E1__a.txt")
    sc.restore(work, case_root, "E1__a.txt")
    names = sorted(p.name for p in (work / "evidence_original_readonly").iterdir())
    assert names == sorted(p.name for p in (case_root / "evidence_original_readonly").iterdir())
