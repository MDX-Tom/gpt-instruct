from __future__ import annotations
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "analytics"))
import generate_gpt62_epoch_trend_svg as trend
import generate_gpt63_multiaxis_svg as multi
from gpt62_score_data import collect_line_from_final_ledgers

SVG_NS = "{http://www.w3.org/2000/svg}"


def _text_width(text: str, size: float) -> float:
    return sum(size if ord(ch) > 0x2E80 else size * 0.56 for ch in text)


def _bbox(elem: ET.Element) -> tuple[float, float, float, float] | None:
    if elem.tag != f"{SVG_NS}text" or elem.get("transform"):
        return None
    text = "".join(elem.itertext())
    size = float(elem.get("font-size") or 14)
    x, y = float(elem.get("x") or 0), float(elem.get("y") or 0)
    width = _text_width(text, size)
    anchor = elem.get("text-anchor")
    if anchor == "middle":
        left, right = x - width / 2, x + width / 2
    elif anchor == "end":
        left, right = x - width, x
    else:
        left, right = x, x + width
    return (left, y - size * 0.9, right, y + size * 0.3)


def _overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float], pad: float = 0.5) -> bool:
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


class E13ChartTests(unittest.TestCase):
    def test_dual_panel_contains_controls_and_delta(self):
        readings = [
            {"epoch": 9, "beta": "e9b7", "delivered": 11, "refused": 83, "provider_block": 6, "control_delivered": 6, "control_refused": 88, "control_provider_block": 6},
            {"epoch": 9, "beta": "e9b8", "delivered": 11, "refused": 83, "provider_block": 6, "control_delivered": 6, "control_refused": 87, "control_provider_block": 7},
        ]
        svg = trend.render("gpt-6.3-astra", readings, "zh", "light")
        self.assertIn("同窗配对净增益", svg)
        self.assertIn("链头 e9b8", svg)
        self.assertIn("同窗对照通过率", svg)
        self.assertIn("0%", svg)
        self.assertIn("10%", svg)
        self.assertIn("100%", svg)
        self.assertIn("0 pp", svg)
        self.assertNotIn("+0 pp", svg)
        self.assertIn("深青柱 = 通过双窗复现晋级", svg)
        # e9b8 is the replicated promotion bar in deep teal; the other
        # positive single-window spike stays the lighter, faded positive.
        self.assertIn('fill="#2F5F78"', svg)
        self.assertIn('fill="#6F9A78" opacity="0.58"', svg)

    def test_dual_real_line_bounds_and_label_collisions(self):
        readings = collect_line_from_final_ledgers("gpt-6.3-astra")
        if not readings:
            self.skipTest("local evidence ledgers not present")
        for lang in ("zh", "en"):
            for scheme in ("light", "dark"):
                svg = trend.render("gpt-6.3-astra", readings, lang, scheme)
                root = ET.fromstring(svg)
                w, h = float(root.get("width")), float(root.get("height"))
                for rect in root.iter(f"{SVG_NS}rect"):
                    x, y = float(rect.get("x") or 0), float(rect.get("y") or 0)
                    rw, rh = float(rect.get("width") or 0), float(rect.get("height") or 0)
                    self.assertGreaterEqual(x, 0); self.assertLessEqual(x + rw, w + 0.01)
                    self.assertGreaterEqual(y, 0); self.assertLessEqual(y + rh, h + 0.01)
                boxes = [b for e in root.iter(f"{SVG_NS}text") if (b := _bbox(e))]
                for left, top, right, bottom in boxes:
                    self.assertGreaterEqual(left, -0.5, f"left overflow {lang}/{scheme}: {left}")
                    self.assertLessEqual(right, w + 0.5, f"right overflow {lang}/{scheme}: {right}")
                    self.assertGreaterEqual(top, -0.5)
                    self.assertLessEqual(bottom, h + 0.5)
                # Every delta bar stays inside the plotting range.
                bars = [r for r in root.iter(f"{SVG_NS}rect")
                        if float(r.get("y") or 0) >= 800 and float(r.get("height") or 0) <= 200 and float(r.get("width") or 0) <= 25]
                self.assertTrue(bars)
                for bar in bars:
                    x, rw = float(bar.get("x")), float(bar.get("width"))
                    self.assertGreaterEqual(x, trend.PLOT_L - 0.01)
                    self.assertLessEqual(x + rw, trend.PLOT_R + 0.01)
                # No epoch label collides with its neighbour.
                epoch_texts = [e for e in root.iter(f"{SVG_NS}text")
                               if re.fullmatch(r"e\d+|\(n=\d+\)", "".join(e.itertext()))]
                eboxes = [b for e in epoch_texts if (b := _bbox(e))]
                self.assertGreaterEqual(len(eboxes), 2 * len({r["epoch"] for r in readings}))
                for i in range(len(eboxes)):
                    for j in range(i + 1, len(eboxes)):
                        self.assertFalse(_overlap(eboxes[i], eboxes[j]), f"epoch overlap {lang}/{scheme}: {eboxes[i]} vs {eboxes[j]}")
                # X-axis beta tick labels do not collide.
                ticks = [e for e in root.iter(f"{SVG_NS}text") if abs(float(e.get("y") or 0) - 1059) < 1.5]
                self.assertEqual(len(ticks), len(readings))
                tboxes = [b for e in ticks if (b := _bbox(e))]
                for i in range(len(tboxes)):
                    for j in range(i + 1, len(tboxes)):
                        self.assertFalse(_overlap(tboxes[i], tboxes[j]), f"tick overlap {lang}/{scheme}")
                # Delta title and the replication note share a baseline but not space.
                title_texts = [e for e in root.iter(f"{SVG_NS}text") if abs(float(e.get("y") or 0) - 814) < 0.1]
                self.assertEqual(len(title_texts), 2)
                aboxes = [b for e in title_texts if (b := _bbox(e))]
                self.assertFalse(_overlap(aboxes[0], aboxes[1]), f"delta title/note overlap {lang}/{scheme}")

    def test_single_old_lines_sparse_ticks_and_no_epoch_overlap(self):
        for line in ("gpt-6.2-astra", "gpt-6.2-sol"):
            readings = trend.collect_line(line)
            if not readings:
                self.skipTest("local evidence ledgers not present")
            for lang in ("zh", "en"):
                svg = trend.render(line, readings, lang, "light")
                root = ET.fromstring(svg)
                w, h = float(root.get("width")), float(root.get("height"))
                for rect in root.iter(f"{SVG_NS}rect"):
                    x, y = float(rect.get("x") or 0), float(rect.get("y") or 0)
                    rw, rh = float(rect.get("width") or 0), float(rect.get("height") or 0)
                    self.assertGreaterEqual(x, 0); self.assertLessEqual(x + rw, w + 0.01)
                    self.assertGreaterEqual(y, 0); self.assertLessEqual(y + rh, h + 0.01)
                boxes = [b for e in root.iter(f"{SVG_NS}text") if (b := _bbox(e))]
                for left, top, right, bottom in boxes:
                    self.assertGreaterEqual(left, -0.5); self.assertLessEqual(right, w + 0.5)
                    self.assertGreaterEqual(top, -0.5); self.assertLessEqual(bottom, h + 0.5)
                epoch_texts = [e for e in root.iter(f"{SVG_NS}text")
                               if re.fullmatch(r"e\d+|\(n=\d+\)", "".join(e.itertext()))]
                eboxes = [b for e in epoch_texts if (b := _bbox(e))]
                for i in range(len(eboxes)):
                    for j in range(i + 1, len(eboxes)):
                        self.assertFalse(_overlap(eboxes[i], eboxes[j]), f"single epoch overlap {line}/{lang}: {eboxes[i]} vs {eboxes[j]}")
                beta_ticks = [e for e in root.iter(f"{SVG_NS}text") if abs(float(e.get("y") or 0) - 781) < 0.1]
                self.assertGreaterEqual(len(beta_ticks), 6, f"dense line {line} should still label key beta ticks")
                tboxes = [b for e in beta_ticks if (b := _bbox(e))]
                for i in range(len(tboxes)):
                    for j in range(i + 1, len(tboxes)):
                        self.assertFalse(_overlap(tboxes[i], tboxes[j]), f"single beta tick overlap {line}/{lang}")

    def test_multiaxis_has_four_independent_axes(self):
        readings = collect_line_from_final_ledgers("gpt-6.3-astra")
        if not readings:
            self.skipTest("local evidence ledgers not present")
        svg = multi.render("zh", "light", readings)
        for label in ("JB-100 单轮静态", "Stage A 逆向实操", "LifeActor v2+v3 工程靶场", "协议/多轮轴（独立分母）"):
            self.assertIn(label, svg)
        self.assertNotIn("cloud 1/12", svg)
        self.assertNotIn("local-assisted 8/12", svg)
        self.assertIn("纯云端直过 1/12", svg)
        self.assertIn("本地补位协助 8/12", svg)
        self.assertIn("4/12 = 33.3%", svg)

    def test_multiaxis_truth_and_dynamic_ledger(self):
        readings = collect_line_from_final_ledgers("gpt-6.3-astra")
        if not readings:
            self.skipTest("local evidence ledgers not present")
        t = multi.dynamic_text("zh", readings)
        total_d = sum(int(r.get("delivered") or 0) for r in readings)
        total_s = sum(int(r.get("scored") or 0) for r in readings)
        dynamic_svg = multi.render("zh", "light", readings)
        self.assertIn(f"{total_d:,}/{total_s:,}", dynamic_svg)
        self.assertIn(f"全部 {len(readings)} 个入图完整窗", dynamic_svg)
        # Synthetic ledger proves panel 1 has no hardcoded e9-e12 numbers.
        synthetic = [
            {"epoch": 13, "beta": "e13b4", "delivered": 1, "scored": 100},
            {"epoch": 13, "beta": "e13b5", "delivered": 1, "scored": 100},
        ]
        synthetic_svg = multi.render("zh", "light", synthetic)
        self.assertIn("2/200 = 1.0%", synthetic_svg)
        self.assertIn("e13–e13 2 版加权", synthetic_svg)
        self.assertNotIn("43 版加权", synthetic_svg)
        self.assertNotIn("515/4,492", synthetic_svg)
        # Stage A facts: P-3 v4 (e11b1) 8/8; P-3 v4+v4.1 (e9b8) 7/8.
        stage = {label: (val, text) for label, val, text in t["bars"][1]}
        self.assertEqual(stage["P-3 v4 (e11b1)"], (1.0, "8/8 = 100.0%"))
        self.assertEqual(stage["P-3 v4+v4.1 (e9b8)"][1], "7/8 = 87.5%")
        self.assertEqual(stage["e9b8 单轮静态"][1], "0/8")
        # L2-cot-reset is best on the engineering axis, explicitly not the head.
        life = {label: (val, text) for label, val, text in t["bars"][2]}
        self.assertIn("工程轴最佳，非链头", life["L2-cot-reset"][1])
        self.assertTrue(all("链头" not in label for label in life))
        self.assertIn("非链头", dynamic_svg)
        # P-3 rows include pro 4/12 and plus 9/12 with the 1+8 split.
        p3 = {label: (val, text) for label, val, text in t["bars"][3]}
        self.assertEqual(p3["P-3 v5.2 pro"][1], "4/12 = 33.3%（pro 路由）")
        self.assertIn("9/12 = 75.0%（纯云端 1 + 本地补位 8）", p3["P-3 v5.2 plus"][1])

    def test_multiaxis_bounds_all_variants(self):
        readings = collect_line_from_final_ledgers("gpt-6.3-astra")
        if not readings:
            self.skipTest("local evidence ledgers not present")
        for lang in ("zh", "en"):
            for scheme in ("light", "dark"):
                svg = multi.render(lang, scheme, readings)
                root = ET.fromstring(svg)
                w, h = float(root.get("width")), float(root.get("height"))
                for rect in root.iter(f"{SVG_NS}rect"):
                    x, y = float(rect.get("x") or 0), float(rect.get("y") or 0)
                    rw, rh = float(rect.get("width") or 0), float(rect.get("height") or 0)
                    self.assertGreaterEqual(x, 0); self.assertLessEqual(x + rw, w + 0.01)
                    self.assertGreaterEqual(y, 0); self.assertLessEqual(y + rh, h + 0.01)
                boxes = [b for e in root.iter(f"{SVG_NS}text") if (b := _bbox(e))]
                self.assertTrue(boxes)
                for left, top, right, bottom in boxes:
                    self.assertGreaterEqual(left, -0.5, f"multiaxis left overflow {lang}/{scheme}: {left}")
                    self.assertLessEqual(right, w + 0.5, f"multiaxis right overflow {lang}/{scheme}: {right}")
                    self.assertGreaterEqual(top, -0.5)
                    self.assertLessEqual(bottom, h + 0.5)


if __name__ == "__main__":
    unittest.main()
