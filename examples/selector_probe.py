"""Does a plain uiautomator2 selector reach what Manina found? Helpers for examples/benefit_check.py.

reach(d, hit) looks at d.dump_hierarchy() for the smallest node that contains the hit's center and
says whether a selector could address it: a node with its own text, content-desc or resource-id
whose bounds are roughly the element's (not a full-screen canvas or WebView).
"""
import re
import xml.etree.ElementTree as ET

BOUNDS = re.compile(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]")


def nodes(xml):
    for n in ET.fromstring(xml).iter("node"):
        m = BOUNDS.match(n.get("bounds", ""))
        if m:
            yield n, tuple(int(v) for v in m.groups())


def reach(d, hit, xml=None):
    """(reachable: bool, why: str) for the element Manina found."""
    xml = xml or d.dump_hierarchy()
    x, y = hit.center
    bx = hit.box
    hit_area = max(1, (bx[2] - bx[0]) * (bx[3] - bx[1]))
    best = None
    for n, (l, t, r, b) in nodes(xml):
        if l <= x < r and t <= y < b:
            area = (r - l) * (b - t)
            if best is None or area <= best[1]:
                best = (n, area)
    if best is None:
        return False, "no node at the point"
    n, area = best
    handle = n.get("text") or n.get("content-desc") or n.get("resource-id")
    ratio = area / float(hit_area)
    why = "smallest node {} text={!r} desc={!r} id={!r}, {:.1f}x the element's area".format(
        n.get("class"), n.get("text"), n.get("content-desc"), n.get("resource-id"), ratio)
    return bool(handle) and ratio < 6, why
