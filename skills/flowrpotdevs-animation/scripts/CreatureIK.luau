--!strict
--[[
	CreatureIK: an IKControl for a Motor6D chain on a part-built creature, with hinge or ball-socket
	limits whose attachments sit exactly at the Motor6D pivots, and a reach clamp.

	Status: NOT RUN IN STUDIO. Written from the rules in references/roblox.md; adapt and test before
	production.

	Part of flowrpotdevs-animation. MIT License, Copyright (c) 2026 Flowerpotqq (see LICENSE).
	Adapted from IKSetup.lua in nonlooped/roblox-suite (github.com/nonlooped/roblox-suite, commit
	c714ea4), MIT License, Copyright (c) 2026 nonlooped. Full notice: THIRD-PARTY-NOTICES.md.

	Changes from the original: the IKControl starts disabled (IK is off by default); Weight defaults
	to 0.999 (1.0 has twisted necks) and is set from its own field, not from a "p" setting; a Pole is
	supported; limit attachments are placed from the Motor6D's C0 and C1, so the limit turns about
	the same pivot and axis as the joint; ball-socket limits and a reach clamp are added.

	Joint frame convention (references/blender.md): the Motor6D's C0 and C1 are the joint frame,
	with X on the hinge axis. A HingeConstraint also turns about its attachments' X axis, so the
	attachments take C0 and C1 unchanged.

	Use (client, where the creature animates):
		local hipLimit = CreatureIK.limitHinge(model, hipMotor, -60, 30)
		local kneeLimit = CreatureIK.limitHinge(model, kneeMotor, 0, 110)
		local ik = CreatureIK.create({
			parent = controller, chainRoot = upperLeg, endEffector = foot,
			target = footTarget, pole = kneePole,
		})
		CreatureIK.setEnabled(ik, true)     -- on a FootDown marker, say
]]

local CreatureIK = {}

export type Config = {
	parent: Instance, -- the AnimationController (or the model)
	chainRoot: BasePart,
	endEffector: BasePart,
	target: Attachment | BasePart,
	pole: (Attachment | BasePart)?,
	type: Enum.IKControlType?, -- Position for a foot, LookAt for a head
	smoothTime: number?,
	weight: number?,
	enabled: boolean?,
}

local function asAttachment(item: Attachment | BasePart, name: string): Attachment
	if item:IsA("Attachment") then
		return item
	end
	local found = item:FindFirstChild(name)
	if found and found:IsA("Attachment") then
		return found
	end
	local attachment = Instance.new("Attachment")
	attachment.Name = name
	attachment.Parent = item
	return attachment
end

function CreatureIK.create(config: Config): IKControl
	local ik = Instance.new("IKControl")
	ik.Type = config.type or Enum.IKControlType.Position
	ik.ChainRoot = config.chainRoot
	ik.EndEffector = config.endEffector
	ik.Target = asAttachment(config.target, "IKTarget")
	if config.pole then
		ik.Pole = asAttachment(config.pole, "IKPole")
	end
	ik.SmoothTime = config.smoothTime or 0.1
	ik.Weight = config.weight or 0.999
	ik.Enabled = config.enabled == true -- off by default
	ik.Parent = config.parent
	return ik
end

-- Weight 0 still costs: switch it off instead.
function CreatureIK.setEnabled(ik: IKControl, on: boolean)
	ik.Enabled = on
end

local function pivotAttachments(motor: Motor6D, name: string): (Attachment, Attachment)
	local part0 = assert(motor.Part0, "Motor6D has no Part0")
	local part1 = assert(motor.Part1, "Motor6D has no Part1")
	local a0 = Instance.new("Attachment")
	a0.Name = name .. "_A0"
	a0.CFrame = motor.C0 -- the joint frame in Part0's space
	a0.Parent = part0
	local a1 = Instance.new("Attachment")
	a1.Name = name .. "_A1"
	a1.CFrame = motor.C1 -- the same frame in Part1's space
	a1.Parent = part1
	return a0, a1
end

-- A hinge limit at the joint, in degrees from the as-built pose (the rig check's safe range).
function CreatureIK.limitHinge(model: Instance, motor: Motor6D, lowerDeg: number, upperDeg: number): HingeConstraint
	local a0, a1 = pivotAttachments(motor, motor.Name .. "_Limit")
	local hinge = Instance.new("HingeConstraint")
	hinge.Name = motor.Name .. "_Limit"
	hinge.Attachment0 = a0
	hinge.Attachment1 = a1
	hinge.LimitsEnabled = true
	hinge.LowerAngle = lowerDeg
	hinge.UpperAngle = upperDeg
	hinge.Restitution = 0
	hinge.Parent = model -- same model as the IKControl
	return hinge
end

-- A cone limit for a joint that turns two ways (neck, wrist, tail root). 80 deg suits a wrist.
function CreatureIK.limitBall(model: Instance, motor: Motor6D, coneDeg: number, twistLowerDeg: number?, twistUpperDeg: number?): BallSocketConstraint
	local a0, a1 = pivotAttachments(motor, motor.Name .. "_Limit")
	local ball = Instance.new("BallSocketConstraint")
	ball.Name = motor.Name .. "_Limit"
	ball.Attachment0 = a0
	ball.Attachment1 = a1
	ball.LimitsEnabled = true
	ball.UpperAngle = coneDeg
	if twistLowerDeg and twistUpperDeg then
		ball.TwistLimitsEnabled = true
		ball.TwistLowerAngle = twistLowerDeg
		ball.TwistUpperAngle = twistUpperDeg
	end
	ball.Restitution = 0
	ball.Parent = model
	return ball
end

-- The chain's reach: the sum of distances between successive joint pivots, root to effector.
function CreatureIK.reach(motors: { Motor6D }, effectorTip: Vector3): number
	local total = 0
	local last: Vector3? = nil
	for _, motor in motors do
		local part0 = motor.Part0
		if part0 then
			local pivot = (part0.CFrame * motor.C0).Position
			if last then
				total += (pivot - last).Magnitude
			end
			last = pivot
		end
	end
	if last then
		total += (effectorTip - last).Magnitude
	end
	return total
end

-- Keep the target within 95 percent of the reach, or the chain locks straight and pops.
function CreatureIK.clampTarget(rootPivot: Vector3, wanted: Vector3, reach: number): Vector3
	local offset = wanted - rootPivot
	local limit = reach * 0.95
	if offset.Magnitude <= limit or offset.Magnitude == 0 then
		return wanted
	end
	return rootPivot + offset.Unit * limit
end

return CreatureIK
