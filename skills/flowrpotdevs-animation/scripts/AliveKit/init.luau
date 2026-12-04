--!nonstrict
-- AliveKit: makes part-built aliens (Motor6D rigs, no Animator) feel alive from ONE row of data per species:
-- never-still loops, look-at with interest scores, startle and happy hop, sleep standing, pinned-foot walk, spring
-- chains (damping 0.6), blinks. Client-side and cosmetic: every client animates what it sees. One PreSimulation loop
-- drives every alien; LOD keeps at most 8 (Rows.shared.lod.cap) fully alive.
--
--   local AliveKit = require(path.AliveKit)
--   local h = AliveKit.register(model, "StandinBiped")   -- a row name in Rows.species, or a row table
--   h:onMarker(function(name) ... end)                    -- "HopLand", "StartleHit", "SleepStart", "FootDown_L", ...
--   AliveKit.junkLanded(position)                         -- every registered alien checks its own range
--   h:collected()                                         -- the happy hop (the rarity row picks light or heavy)
--   h:setSpeed(studsPerSecond)                            -- rows with legs.mode "pinned" (types K and A; not run)
--
-- The model: a PrimaryPart (the anchored body), one Motor6D per row bone NAMED by the bone ("Neck.1"), its X axis
-- the joint axis and its C0 at the rest angle (what a rig builder from rig.json makes). The angle a motor shows is
-- Transform = CFrame.Angles(rad(angle - rest), 0, 0). Lids are the Part1 of the row's blink.lids motors.
-- The model's pivot is its file origin facing the file's +Z (the rig builder sets it); base = pivot * a half turn.
--
-- NOT RUN in Roblox: not type-checked, not linted, not tried in Studio. What is unverified: BulkMoveTo carrying the motor-joined parts with the anchored root; Transform written in
-- PreSimulation holding with no Animator; the cost per alien. references/alivekit.md, "The phone test", measures them.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local Alien = require(script.Alien)
local Parts = require(script.Parts)
local Rows = require(script.Rows)

local AliveKit = {}
AliveKit.Rows = Rows
AliveKit.Alien = Alien
AliveKit.lastStepMs = 0
AliveKit.tiers = { full = 0, mid = 0, rest = 0, off = 0 }

local FLIP = CFrame.Angles(0, math.pi, 0) -- the pivot looks along the file's +Z; CFrame LookVector is -Z
local list = {}
local conn: RBXScriptConnection? = nil
local frameNo = 0
local seedNext = 0

local Handle = {}
Handle.__index = Handle

local function writeRest(h)
	for _, m in h.motors do
		m.Transform = CFrame.identity
	end
	for b, p in h.lidParts do
		p.Transparency = 1
		h.lidShown[b] = false
	end
	if h.eyes then
		for _, e in h.eyes do
			e.part.Size = e.size
		end
		h.eyeStep = 0
	end
	h.root.CFrame = h.alien.base * h.rootRel
	h.atRest = true
end

local function writePose(h, pose, parts, cfs)
	local bones = h.row.bones
	for b, a in pose.angles do
		local m = h.motors[b]
		if m then
			m.Transform = CFrame.Angles(math.rad(a - bones[b].rest), 0, 0)
		end
	end
	for b, shown in pose.lids do
		local p = h.lidParts[b]
		if p and h.lidShown[b] ~= shown then
			p.Transparency = if shown then 0 else 1
			h.lidShown[b] = shown
		end
	end
	if h.eyes and pose.eyes then
		local q = math.floor(pose.eyes * 20 + 0.5) -- 20 steps: no property write while the eye is still
		if q ~= h.eyeStep then
			h.eyeStep = q
			for _, e in h.eyes do
				e.part.Size = Vector3.new(e.size.X, math.max(0.04, e.size.Y * (1 - q / 20)), e.size.Z)
			end
		end
	end
	table.insert(parts, h.root)
	table.insert(cfs, h.alien.body * h.rootRel)
	h.atRest = false
end

local function step(dt: number)
	debug.profilebegin("AliveKit")
	local t0 = os.clock()
	frameNo += 1
	for i = #list, 1, -1 do -- a destroyed model leaves the kit by itself
		if list[i].root.Parent == nil then
			table.remove(list, i)
		end
	end
	local lod = Rows.shared.lod
	local cam = workspace.CurrentCamera
	local camPos = cam.CFrame.Position
	local players = {}
	for _, p in Players:GetPlayers() do
		local ch = p.Character
		local head = ch and (ch:FindFirstChild("Head") or ch.PrimaryPart)
		if head then
			table.insert(players, { id = "player:" .. p.UserId, pos = head.Position })
		end
	end
	local dists, onScreen, everyone = {}, {}, {}
	for i, h in list do
		local hp = h.alien.body * h.alien.lookPivot
		everyone[i] = { id = "alien:" .. h.id, pos = hp }
		dists[i] = (hp - camPos).Magnitude
		local _, vis = cam:WorldToViewportPoint(hp)
		if not vis then -- a big alien can be on screen with its head off it
			_, vis = cam:WorldToViewportPoint(h.root.Position)
		end
		onScreen[i] = vis
	end
	local tiers = Parts.lodTiers(dists, onScreen, lod)
	local count = { full = 0, mid = 0, rest = 0, off = 0 }
	local parts, cfs = {}, {}
	for i, h in list do
		local tier = tiers[i]
		count[tier] += 1
		h.tier = tier
		local sdt = nil
		if tier == "full" then
			sdt = dt + h.acc
			h.acc = 0
		elseif tier == "mid" then
			h.acc += dt
			if (frameNo + i) % lod.midEvery == 0 then -- staggered, so the mid aliens do not all step on one frame
				sdt = h.acc
				h.acc = 0
			end
		else
			h.alien:skip(dt + h.acc)
			h.acc = 0
			if tier == "rest" and not h.atRest then
				writeRest(h)
			end
		end
		if sdt then
			local pose = h.alien:step(sdt, { players = players, aliens = everyone, self = "alien:" .. h.id, speed = h.speed })
			writePose(h, pose, parts, cfs)
			if #pose.markers > 0 then
				for _, fn in h.listeners do
					for _, m in pose.markers do
						task.spawn(fn, m)
					end
				end
			end
		end
	end
	if #parts > 0 then
		workspace:BulkMoveTo(parts, cfs, Enum.BulkMoveMode.FireCFrameChanged)
	end
	AliveKit.tiers = count
	AliveKit.lastStepMs = (os.clock() - t0) * 1000
	debug.profileend()
end

local function ensureLoop()
	if conn == nil then
		conn = RunService.PreSimulation:Connect(step)
	end
end

-- opts: seed (number), sleepAfter (seconds idle before sleep), root (BasePart), base (CFrame, the file frame in the
-- world), eyes ({BasePart} scaled shut on a blink: box stand-ins)
function AliveKit.register(model: Model, row, opts)
	opts = opts or {}
	if RunService:IsServer() and not RunService:IsClient() then
		warn("AliveKit: register on the client; the alive layer is cosmetic and local")
	end
	if type(row) == "string" then
		row = assert(Rows.species[row], "AliveKit: no row named " .. tostring(row))
	end
	local root = opts.root or model.PrimaryPart
	assert(root, "AliveKit: the model needs a PrimaryPart (the anchored body)")
	local base = opts.base or (model:GetPivot() * FLIP)
	local motors, lidParts, missing = {}, {}, {}
	for _, d in model:GetDescendants() do
		if d:IsA("Motor6D") and row.bones[d.Name] then
			motors[d.Name] = d
			local r = d:GetAttribute("restDegrees")
			if r ~= nil and math.abs(r - row.bones[d.Name].rest) > 1e-3 then
				warn(("AliveKit: %s rests at %s in the model, %s in the row"):format(d.Name, tostring(r), tostring(row.bones[d.Name].rest)))
			end
		end
	end
	for b in row.bones do
		if not motors[b] then
			table.insert(missing, b)
		end
	end
	if #missing > 0 then
		table.sort(missing)
		warn("AliveKit: no Motor6D named " .. table.concat(missing, ", ") .. " in " .. model:GetFullName())
	end
	for _, b in row.blink.lids or {} do
		local m = motors[b]
		if m and m.Part1 then
			lidParts[b] = m.Part1
		end
	end
	local eyes = nil
	if opts.eyes then
		eyes = {}
		for _, p in opts.eyes do
			table.insert(eyes, { part = p, size = p.Size })
		end
	end
	seedNext += 1
	local h = setmetatable({
		id = seedNext,
		model = model,
		row = row,
		root = root,
		rootRel = base:Inverse() * root.CFrame,
		motors = motors,
		lidParts = lidParts,
		lidShown = {},
		eyes = eyes,
		eyeStep = -1,
		alien = Alien.new(row, Rows, { seed = opts.seed or seedNext, t0 = 0, sleepAfter = opts.sleepAfter, base = base }),
		speed = 0,
		tier = "full",
		acc = 0,
		atRest = false,
		listeners = {},
	}, Handle)
	table.insert(list, h)
	ensureLoop()
	return h
end

function AliveKit.junkLanded(pos: Vector3)
	for _, h in list do
		h.alien:junkLanded(pos)
	end
end

function AliveKit.count(): number
	return #list
end

function Handle:collected()
	self.alien:collected()
end

function Handle:setSpeed(v: number)
	self.speed = v
end

-- the game moved the alien (a new home spot): pivot = the model pivot it should stand on
function Handle:setPivot(pivot: CFrame)
	self.alien.base = pivot * FLIP
end

function Handle:onMarker(fn: (string) -> ()): () -> ()
	table.insert(self.listeners, fn)
	return function()
		local i = table.find(self.listeners, fn)
		if i then
			table.remove(self.listeners, i)
		end
	end
end

function Handle:unregister()
	local i = table.find(list, self)
	if i then
		table.remove(list, i)
	end
	if self.root.Parent then
		writeRest(self)
	end
	if #list == 0 and conn then
		conn:Disconnect()
		conn = nil
	end
end

return AliveKit
