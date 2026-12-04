import unittest

import rig_handoff as handoff


def joint(name, parent, pivot, axis, role="leg"):
    return dict(name=name, parent=parent, pivot=pivot, axis=axis, role=role)


def gesture():
    axis = [1, 0, 0]
    bones = [joint("Root", None, [0, 0, 0], [0, 1, 0], "root"),
             joint("Head", "Root", [0, 4, 0], axis, "head")]
    spec = {"format": "flowrpot-animation-handoff/1", "motion": "nod", "joints": [
        dict(bone="Head", parent="Root", socket=[0, 4, 0], axis=axis, role="head", sweep=[-8, 12],
             positive="lowers the nose", negative="lifts the nose", minimumDegrees=4)]}
    return dict(format="flowrpot-rig/1", bones=bones), spec


class HandoffTests(unittest.TestCase):
    def test_plan_accepts_hinge(self):
        rig, spec = gesture()
        self.assertEqual(handoff.check_plan(rig, spec), [])

    def test_reversed_axis_is_not_a_matching_connection(self):
        rig, spec = gesture()
        rig["bones"][1]["axis"] = [-1, 0, 0]
        self.assertTrue(any("axis" in x for x in handoff.check_plan(rig, spec)))

    def test_socket_error_is_not_hidden_by_bone_name(self):
        rig, spec = gesture()
        rig["bones"][1]["pivot"][2] += .8
        self.assertTrue(any("socket" in x for x in handoff.check_plan(rig, spec)))

    def test_probe_detects_hidden_backwards_motion(self):
        z = [0., 0., 0.3, -0.2, 0.5, 0.5]
        feet = [(0., 0., p) for p in z]
        samples = [True, True, False, False, True, True]
        bottoms = [0, 0, .1, .1, 0, 0]
        m = handoff.contact_metrics(feet, bottoms, samples, 0)
        self.assertAlmostEqual(m["backtrack"], .5)
        self.assertAlmostEqual(m["slide"], 0.)
        self.assertEqual(m["completedSwings"], 1)

    def test_probe_counts_low_rocking_corners(self):
        m = handoff.contact_metrics([(0., 0., 0.)] * 4, [0., -.11, .2, 0.], [True, True, False, True], 0)
        self.assertAlmostEqual(m["sink"], .11)

    def test_probe_checks_stance_lift_and_missing_swing(self):
        m = handoff.contact_metrics([(0., 0., 0.)] * 3, [0., .12, .01], [True, True, True], 0)
        self.assertAlmostEqual(m["stanceLift"], .12)
        self.assertEqual(m["completedSwings"], 0)

    def test_minimum_uses_the_weakest_complete_swing(self):
        z = [0., .1, .5, 1., 1.1, 1.2, 1.2]
        stance = [True, False, False, True, False, True, True]
        rise = [0., .2, .3, 0., .03, 0., 0.]
        m = handoff.contact_metrics([(0.,0.,v) for v in z], rise, stance, 0)
        self.assertEqual(m["touchdowns"], 2)
        self.assertEqual(m["completedSwings"], 2)
        self.assertAlmostEqual(m["forward"], .2)
        self.assertAlmostEqual(m["swingLift"], .03)

    def test_gesture_needs_real_joint_motion(self):
        rig, spec = gesture()
        del spec["joints"][0]["minimumDegrees"]
        self.assertTrue(any("minimumDegrees" in x for x in handoff.check_plan(rig, spec)))

    def test_two_static_frames_do_not_prove_a_gesture(self):
        rig, spec = gesture()
        binds = {"format": "flowrpot-blender-bindings/1", "joints": {"Head": {"parent":"Root","socket":[0,4,0],"axis":[1,0,0]}}}
        frames = {"frames":[{"t":0., "angles":{"Head":0}},{"t":1/30,"angles":{"Head":0}}]}
        proof = {"checkedFrames":2, "worstVisiblePokes":0}
        result = handoff.check_bake(rig, spec, binds, frames, proof)
        self.assertFalse(result["passed"])
        self.assertTrue(any("probe moves" in x for x in result["errors"]))

    def test_empty_baked_evidence_is_rejected(self):
        rig, spec = gesture()
        binds = {"format": "flowrpot-blender-bindings/1", "joints": {"Head": {"parent":"Root","socket":[0,4,0],"axis":[1,0,0]}}}
        frame = {"t": 0., "angles": {"Head": 8}}
        result = handoff.check_bake(rig, spec, binds, {"frames":[frame]}, {})
        self.assertFalse(result["passed"])

    def test_non_locomotion_does_not_invent_legs(self):
        rig, spec = gesture()
        binds = {"format": "flowrpot-blender-bindings/1", "joints": {"Head": {"parent":"Root","socket":[0,4,0],"axis":[1,0,0]}}}
        frames = {"frames":[{"t":0., "angles":{"Head":-4}},{"t":1/30,"angles":{"Head":6}}]}
        proof = {"checkedFrames":2, "worstVisiblePokes":2}
        result = handoff.check_bake(rig, spec, binds, frames, proof)
        self.assertTrue(result["passed"], result)


if __name__ == "__main__":
    unittest.main()
