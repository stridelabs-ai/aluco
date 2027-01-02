"""The window on a very large screen, in a corner of one, and with hundreds of skills."""

from __future__ import annotations

import time

import pytest

from window import WINDOW, Window

pytestmark = [pytest.mark.window, pytest.mark.skipif(not WINDOW.exists(), reason="the window isn't built")]


@pytest.fixture
def many(home):
    home.agents()
    for i in range(500):
        home.skill(f"skill-{i:03}", body="line\n" * 100)
    home.skill("a-really-long-name-that-goes-on-and-on-and-never-stops-for-anyone-at-all")
    return home


PAGES = ["Updates", "Problems", "Installers", "Machines", "History", "Skills"]


@pytest.mark.parametrize("width, height", [(2560, 1440), (3440, 1440), (320, 300)])
def test_extreme_sizes(many, width, height):
    with Window(many, width=width, height=height) as w:
        w.see("skill-000")
        for page in PAGES:
            w.click(next(n.name for n in w.nodes() if n.name.split()[:1] == [page]))
            w.settle()
            assert [n.name for n in w.nodes() if n.x + n.w > width + 1] == [], page
        if width > 1000:
            name, last = w.find("skill-000"), w.find("Version")
            assert last.x - name.x < 1400, "the switches are too far from the name to follow the line"


def test_hundreds_of_skills_stay_quick(many):
    began = time.monotonic()
    with Window(many) as w:
        w.see("skill-000")
        assert time.monotonic() - began < 8
        began = time.monotonic()
        for page in PAGES:
            w.click(next(n.name for n in w.nodes() if n.name.split()[:1] == [page]))
            w.settle()
        assert time.monotonic() - began < 12
