# Voxel previews for plan approval

Use the reference and approval workflow in [SKILL.md](../SKILL.md). Choose the style before laying out the plan. A request for the voxel look uses Look A by default. Look B adds raised voxel studs when requested. Record the variant, voxel pitch and paint choices with the plan.

## Make the first review visual

1. Identify the features that must survive at game size from the reference. Examples include a single recessed eye, the gap between harp strings, the outline of a cropped shell, or two clamps gripping the same prop. Check their relative size and overlap from the reference angle before adding surface paint. Mark any camera angle you inferred from a single view.
2. Create the geometry with `plan`. Then render the proposed voxel look from that geometry, while still in Stage 1:

   ```text
   python scripts/flowrpot_model.py plan PLAN.json --out plan-out
   python scripts/flowrpot_model.py voxel plan-out/model.json --out voxel-preview --vox PITCH
   ```

   Set `PITCH` in studs to fit the subject and its smallest defining shapes. Start around 60–80 cubes across the model's main dimension and measure the result. Use `--no-teeth` for creatures whose reference calls for a smooth mouth or no teeth. Where the project has a tested voxel preview pipeline, use it to apply the planned paint, compare the reference angle, sweep combined poses and estimate baked triangles. Keep the commands and data needed to reproduce the pictures.
3. Compare the final-style preview with the reference at matching view, scale and pose. Include a front, side and back view, a clear rest and reveal frame, a 64 px creature and a correctly framed 100 px face. Count eyes from the reference. Choose a camera that shows every defining feature at its intended scale.
4. Check the neutral bounds and floating parts. Sweep the moving assemblies together through the planned reveal and record the worst pose, the overlap and any change to the ground contact. Compare a draft bake with the triangle target when a bake path is available. Flag the specific cause of any overage or retained contact. Treat rigid parts that touch by design as a documented joint or surface decision. Where an estimate or test is unavailable, report the open check.
5. Fix large silhouette, pose and face problems before refining paint. Ask an independent reviewer to compare the final-style board and phone sheet with the source. Give the person the current voxel board, pose views, phone sheet, part list and numbered exploded diagram. Ask for an explicit yes to that plan and voxel preview together.

## Move into production after approval

Save the exact part spec, voxel pitch, paint and render settings that produced the approved preview. Use the game's verified mesh bake and Roblox import workflow when available. Check each LOD at its expected swap size as well as against its triangle target. Retain the visible features that identify the subject and verify that rigged details still follow their joints. Record Studio and real-device results when available.

An approved appearance can proceed to production refinement. An unresolved unintended collision or triangle overage remains open for delivery until it is fixed or the owner accepts that specific exception.
