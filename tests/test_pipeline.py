"""Run with python -B -m unittest discover -s tests from the repository root."""
import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

model, animation, cinema = [Path("skills/flowrpotdevs-" + s) for s in ("model", "animation", "cinematics")]
sys.path.insert(0, str(model / "scripts"))
import planner
import studkit


def run(script, *args, error=None):
    result = subprocess.run([sys.executable, "-B", script, *args], text=True, capture_output=True)
    if error and result.returncode and error in result.stderr:
        return
    if error or result.returncode:
        raise AssertionError(result.stdout + result.stderr)


class Reveal(unittest.TestCase):
    def test_three_skills(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            spec = planner.build(dict(name="Observatory", parts=[
                dict(id="P01", name="Observatory body", size=[3, 1, 2], at=[0, .5, 0], color="#774411"),
                dict(id="P02", name="Lid", parent="P01", size=[3, .2, 2], at=[0, 1.1, 0], color="#AA7711")],
                joints=[dict(part="P02", pivot=[0, 1, -1], axis=[-1, 0, 0], bone="Lid", open=65, ease=.5)]))
            spec["dust"] = {"old": True}
            studkit.save(spec, folder / "model.json")
            tool = model / "scripts/flowrpot_model.py"
            output = folder / "smooth"
            run(tool, "stud", folder / "model.json", "--out", output, "--no-studs", "--no-dust")
            smooth = json.loads((output / "model.json").read_text())
            self.assertNotIn("dust", smooth)
            self.assertEqual(smooth["triangleCount"], spec["triangleCount"])
            self.assertEqual(smooth["parts"][1]["hex"], "#AA7711")
            self.assertEqual(json.loads((output / "stud_report.json").read_text())["count"], 0)
            run(tool, "check", output / "model.json")
            run(tool, "stud", folder / "model.json", "--out", folder / "stud", "--no-dust")
            self.assertGreater(json.loads((folder / "stud/stud_report.json").read_text())["count"], 0)
            rig = output / "rig.json"
            motion = json.loads((animation / "references/custom-motion.md").read_text(encoding="utf8").split("```json")[1].split("```")[0])
            keys = folder / "keys.json"
            keys.write_text(json.dumps(motion))
            limits = folder / "ranges.md"
            limits.write_text("| Bone | Clean | Pose |\n|---|---|---|\n| Lid | 0 to 70 | rest |\n")
            args = [animation / "scripts/custom_motion.py", keys, "--rig", rig, "--ranges", limits, "--out"]
            run(*args, folder / "take")
            clip = folder / "take/action.json"
            take = json.loads(clip.read_text())["clips"]["Unseal"]
            self.assertEqual(take["tracks"]["Lid"][6], [.25, 0])
            self.assertEqual(take["tracks"]["Lid"][18:], [[i / 24, 65] for i in range(18, 49)])
            frames = ET.parse(folder / "take/Clip.rbxmx").findall(".//Item[@class='Keyframe']")
            self.assertEqual(len(frames), 49)
            self.assertEqual(frames[18].find(".//Item[@class='KeyframeMarker']/Properties/string").text, "Open")
            self.assertEqual(float(frames[18].find("Properties/float").text), .75)
            setup = folder / "setup.luau"
            setup.write_text('return {body="Base", joints={{name="Lid", part="Door"}}}')
            run(*args, folder / "mapped", "--setup", setup)
            xml = (folder / "mapped/Clip.rbxmx").read_text()
            self.assertIn(">Door</string>", xml)
            self.assertIn(">Base</string>", xml)
            setup.write_text('return {body="Base"}')
            run(*args, folder / "unmapped", "--setup", setup, error="Setup must map")
            motion["tracks"]["Lid"][2][1] = 71
            keys.write_text(json.dumps(motion))
            run(*args, folder / "invalid", error="outside")
            plan = json.loads((cinema / "assets/reveal.json").read_text())
            plan.update(clip="Unseal", bones=["Lid"])
            beat = plan["beats"][2]
            del beat["t"]
            beat["marker"] = "Open"
            shot = folder / "shot.json"
            shot.write_text(json.dumps(plan))
            cmd = [cinema / "scripts/timeline.py", shot, "--action", clip, "--rig", rig, "--out"]
            run(*cmd, folder / "linked.json")
            timed = json.loads((folder / "linked.json").read_text())["beats"][2]
            self.assertEqual((timed["t"], timed["k"], timed["repeatT"]), (.75, .375, .5625))
            for field, value, error in [("seconds", 3, "lengths differ"), ("bones", ["Wing"], "Unknown reveal bone"),
                                        ("model", "Other", "Wrong rig")]:
                shot.write_text(json.dumps({**plan, field: value}))
                run(*cmd, folder / "bad.json", error=error)
            beat["marker"] = "Typo"
            shot.write_text(json.dumps(plan))
            run(*cmd, folder / "bad.json", error="ambiguous marker")
