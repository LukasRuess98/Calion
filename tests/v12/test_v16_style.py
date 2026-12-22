"""Tests for the v16 figure style helpers (no solver): number formats of R5/R6, interval coding of R3, ECM format of R7."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "paper_2" / "figures_v16"))
import _style_v16 as st  # noqa: E402


def test_storage_label_has_mwh_and_m3_like_the_order_example():
    assert st.storage_label(146, 5529.56) == "146 MWh (5,530 m³)"


def test_interval_text_uses_true_minus_and_no_dash():
    assert st.fmt_iv(-0.311, -0.263, 2, sign=True) == "−0.31 to −0.26"
    assert st.fmt_iv(1.439, 1.5, 2, sign=True) == "+1.44 to +1.50"
    assert "–" not in st.fmt_iv(1, 2) and "—" not in st.fmt_iv(1, 2)


def test_not_resolved_interval_is_hollow_with_grey_edge():
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots()
    r = st.interval_bar(ax, 0, -1.0, 2.0, st.HP, resolved=False)
    assert r.get_facecolor()[:3] == (1.0, 1.0, 1.0)
    f = st.interval_bar(ax, 1, 1.0, 2.0, st.HP, resolved=True)
    assert f.get_facecolor() != r.get_facecolor()
    plt.close(fig)


def test_palette_is_the_review_paper_palette():
    assert (st.STORAGE, st.HP, st.REF, st.WORSE) == ("#179C7D", "#005B7F", "#8C9EA8", "#F58220")


def test_ecm_widths_and_minimum_sizes():
    assert round(st.W_SINGLE / st.MM) == 90 and round(st.W_DOUBLE / st.MM) == 190
    assert min(st.FS_TICK, st.FS_LABEL, st.FS_NOTE, st.FS_PANEL) >= 7.0 and st.LW_MIN >= 0.5


@pytest.mark.parametrize("variant", ["sans", "serif"])
def test_apply_sets_embeddable_fonts(variant):
    import matplotlib as mpl
    try:
        fam = st.apply(variant)
    except SystemExit:
        pytest.skip("Latin Modern not available on this machine")
    assert mpl.rcParams["pdf.fonttype"] == 42 and fam
