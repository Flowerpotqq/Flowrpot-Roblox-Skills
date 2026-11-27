--!strict
-- Viewer for a flowrpotdevs-model build. Generated places put Data and Mesh beside this script's
-- target in ReplicatedStorage.FlowrpotModel; this client script builds every part as an exact
-- mesh, plays the reveal (rest, open, hold, return) with the idle sway, and runs the dust.
--
-- EditableMesh has a strict client memory budget, so the parts build ONE AT A TIME: each finished
-- mesh becomes opaque DataModel content and its editable copy is destroyed. A part whose mesh
-- fails is drawn as a box of its size, and the Output names it.

local AssetService = game:GetService("AssetService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("FlowrpotModel")
local Data = require(Shared:WaitForChild("Data")) :: any
local Mesh = require(Shared:WaitForChild("Mesh")) :: any

local PAUSE = 2.5 -- seconds at rest between reveals
-- An empty texture draws each mote as a solid square, which matches the studs. The soft glow
-- texture it replaced could not be seen at 0.16 studs against a daylight sky (Anvilwing v4.3).
local MOTE = ""
local SPARK = "rbxasset://textures/particles/sparkles_main.dds"

local model = Instance.new("Model")
model.Name = Data.name

local parts: { BasePart } = table.create(#Data.parts)
local exactCount, blockCount = 0, 0
local keepAlive = {}

local function buildExact(p): BasePart?
	local m = Mesh[p.id]
	local ok, result = pcall(function()
		local em = AssetService:CreateEditableMesh()
		if not em then
			error("CreateEditableMesh returned nil (client editable memory used up)")
		end
		local v, f = m.v, m.f
		-- unshared corners: every triangle gets its own vertices, so the normals are flat
		for k = 1, #f, 3 do
			local a = (f[k] - 1) * 3
			local b = (f[k + 1] - 1) * 3
			local c = (f[k + 2] - 1) * 3
			em:AddTriangle(
				em:AddVertex(Vector3.new(v[a + 1], v[a + 2], v[a + 3])),
				em:AddVertex(Vector3.new(v[b + 1], v[b + 2], v[b + 3])),
				em:AddVertex(Vector3.new(v[c + 1], v[c + 2], v[c + 3]))
			)
		end
		local content = Content.fromObject(em)
		local okOpaque, res, opaque = pcall(function()
			return AssetService:CreateDataModelContentAsync(content)
		end)
		local useOpaque = okOpaque and opaque ~= nil and res ~= nil and res.Name == "Success"
		local part = AssetService:CreateMeshPartAsync(if useOpaque then opaque else content, {
			CollisionFidelity = Enum.CollisionFidelity.Box,
		})
		if useOpaque then
			em:Destroy()
		else
			table.insert(keepAlive, em)
		end
		return part
	end)
	if ok then
		exactCount += 1
		return result
	end
	warn(
		string.format(
			"[%s] exact mesh failed for %s %s, box stand-in: %s",
			Data.name,
			p.id,
			p.name,
			tostring(result)
		)
	)
	return nil
end

local function restCFrame(r): CFrame
	return CFrame.new(r[10], r[11], r[12], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9])
end

local rests: { CFrame } = table.create(#Data.parts)
local centres: { CFrame } = table.create(#Data.parts)
for i, p in Data.parts do
	local part = buildExact(p)
	if not part then
		blockCount += 1
		local box = Instance.new("Part")
		box.Size = Vector3.new(
			math.max(p.size[1], 0.05),
			math.max(p.size[2], 0.05),
			math.max(p.size[3], 0.05)
		)
		part = box
	end
	local bp = part :: BasePart
	bp.Name = p.id .. " " .. p.name
	bp.Anchored = true
	bp.CanCollide = false
	bp.CanQuery = false
	bp.CanTouch = false
	bp.CastShadow = true
	bp.Material = if p.material == "Neon" then Enum.Material.Neon else Enum.Material.SmoothPlastic
	bp.Color = Color3.fromHex(p.hex)
	bp.Transparency = 1 - p.opacity
	rests[i] = restCFrame(p.rest)
	centres[i] = CFrame.new(p.center[1], p.center[2], p.center[3])
	bp.CFrame = rests[i] * centres[i]
	bp.Parent = model
	parts[i] = bp
	if i % 8 == 0 then
		task.wait() -- keep the client responsive while the meshes build
	end
end
model.Parent = workspace
print(
	string.format(
		"[%s] %d exact meshes, %d box stand-ins, %d triangles, %d studs (%d editable kept)",
		Data.name,
		exactCount,
		blockCount,
		Data.triangles,
		Data.studs,
		#keepAlive
	)
)

-- Joints: a part turns with its parent's delta, then its own rotation about the pivot.
local jointOf: { [number]: any } = {}
for _, j in Data.joints do
	jointOf[j.index] = j
end

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

local function angleAt(j, t: number, clock: number): number
	local w
	if t < j.start + j.ease then
		w = if j.ease > 0 then smooth((t - j.start) / j.ease) else (if t >= j.start then 1 else 0)
	elseif t < j.start + j.ease + j.hold then
		w = 1
	else
		w = 1 - (if j.ret > 0 then smooth((t - j.start - j.ease - j.hold) / j.ret) else 1)
	end
	local a = j.rest + (j.catch - j.rest) * w
	if j.idle ~= 0 and j.idlePeriod > 0 then
		a += j.idle * math.sin(2 * math.pi * clock / j.idlePeriod + math.rad(j.idlePhase))
	end
	return a
end

local deltas: { CFrame } = table.create(#Data.parts)
local cframes: { CFrame } = table.create(#Data.parts)
local function pose(t: number, clock: number)
	for i, p in Data.parts do
		local d = if p.parent > 0 then deltas[p.parent] else CFrame.identity
		local j = jointOf[i]
		if j then
			local deg = angleAt(j, t, clock)
			if deg ~= 0 then
				local piv = Vector3.new(j.pivot[1], j.pivot[2], j.pivot[3])
				local axis = Vector3.new(j.axis[1], j.axis[2], j.axis[3])
				d = d
					* CFrame.new(piv)
					* CFrame.fromAxisAngle(axis, math.rad(deg))
					* CFrame.new(-piv)
			end
		end
		deltas[i] = d
		cframes[i] = d * rests[i] * centres[i]
	end
	workspace:BulkMoveTo(parts, cframes, Enum.BulkMoveMode.FireCFrameChanged)
end

-- Dust: fine motes and a few four-point sparkles around the feet and flanks, a burst as the
-- reveal opens. Motes stay where they were emitted, so a moving model leaves a short trail.
type Dust = { emitter: ParticleEmitter, burst: number }
local dust: { Dust } = {}
if Data.dust then
	local D = Data.dust
	local fade = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0),
		NumberSequenceKeypoint.new(0.6, 0.15),
		NumberSequenceKeypoint.new(1, 1),
	})
	-- motes pop in, hold their size and shrink away
	local moteSize = NumberSequence.new({
		NumberSequenceKeypoint.new(0, D.moteSize * 0.4),
		NumberSequenceKeypoint.new(0.15, D.moteSize),
		NumberSequenceKeypoint.new(0.7, D.moteSize * 0.85),
		NumberSequenceKeypoint.new(1, 0),
	})
	local twinkle = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0),
		NumberSequenceKeypoint.new(0.3, D.sparkleSize),
		NumberSequenceKeypoint.new(1, 0),
	})
	for _, d in D.emitters do
		local sparkle = d.kind == "sparkle"
		local a = Instance.new("Attachment")
		a.Name = "Dust_" .. d.id
		a.Position = Vector3.new(d.offset[1], d.offset[2], d.offset[3])
		a.Parent = parts[d.index]
		local e = Instance.new("ParticleEmitter")
		e.Name = "Dust_" .. d.id
		local c = if sparkle then D.sparkleColors else D.moteColors
		e.Texture = if sparkle then SPARK else MOTE
		e.Color = ColorSequence.new(Color3.fromHex(c[1]), Color3.fromHex(c[2]))
		-- additive light vanishes against a bright sky, so motes keep their own colour
		e.LightEmission = if sparkle then 0.7 else 0.15
		e.LightInfluence = 0
		e.Size = if sparkle then twinkle else moteSize
		e.Transparency = fade
		e.Lifetime = NumberRange.new(D.lifetime[1], D.lifetime[2])
		e.Speed = NumberRange.new(D.speed[1], D.speed[2])
		e.SpreadAngle = Vector2.new(D.spread, D.spread)
		e.EmissionDirection = Enum.NormalId.Top
		e.Acceleration = Vector3.new(0, D.lift, 0)
		e.Drag = D.drag
		e.Rotation = NumberRange.new(0, 360)
		e.RotSpeed = NumberRange.new(-40, 40)
		e.Rate = d.rate
		e.LockedToPart = false
		e.Parent = a
		table.insert(dust, { emitter = e, burst = d.burst })
	end
end

local cycle = Data.revealEnd + PAUSE
local clock = 0
local lastT = -1
RunService.RenderStepped:Connect(function(dt: number)
	clock += dt
	local t = if Data.revealEnd > 0 then clock % cycle else 0
	local wrapped = t < lastT
	if Data.dust and t >= Data.dust.burstAt and (lastT < Data.dust.burstAt or wrapped) then
		for _, d in dust do
			if d.burst > 0 then
				d.emitter:Emit(d.burst)
			end
		end
	end
	lastT = t
	pose(t, clock)
end)
