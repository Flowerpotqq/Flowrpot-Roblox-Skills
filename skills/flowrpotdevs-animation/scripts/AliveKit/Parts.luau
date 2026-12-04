--!nonstrict
-- AliveKit parts: Blink, Reaction, the leg solvers LegK (hip-knee-ankle) and LegA (rigid shank), and the Gait (pinned feet).
-- NOT RUN in Roblox: not type-checked, linted or played. The maths follows a Python mirror whose numbers were measured
-- (the mirror is not included); the Luau was checked against it by reading, not by running side by side.

local Maths = require(script.Parent.Maths)

local Parts = {}

---------------------------------------------------------------- Blink: a pure function of time once started
local Blink = {}
Blink.__index = Blink

function Blink.new(cfg, rng, t0: number)
	return setmetatable({ c = cfg, rng = rng, next = t0 + rng:uniform(cfg.gapMin, cfg.gapMax), start = -1e9, double = false }, Blink)
end

function Blink:update(t: number, allowed: boolean)
	local c = self.c
	local one = c.close + c.hold + c.open
	local total = if self.double then 2 * one + c.doubleGap else one
	if t >= self.next and t - self.start > total and allowed then
		self.start = t
		self.double = self.rng:uniform(0, 1) < c.doubleChance
		total = if self.double then 2 * one + c.doubleGap else one
		self.next = t + total + self.rng:uniform(c.gapMin, c.gapMax)
	end
end

function Blink:value(t: number): number
	local c = self.c
	local u = t - self.start
	local one = c.close + c.hold + c.open
	if u < 0 then
		return 0
	end
	if self.double and u >= one + c.doubleGap then
		u -= one + c.doubleGap
	elseif u >= one then
		return 0
	end
	if u < c.close then
		return Maths.ease("quadIn", u / c.close)
	elseif u < c.close + c.hold then
		return 1
	end
	return 1 - Maths.ease("quadOut", (u - c.close - c.hold) / c.open)
end

Parts.Blink = Blink

---------------------------------------------------------------- Reaction / break: a template played as tracks
local Reaction = {}
Reaction.__index = Reaction

function Reaction.new(name: string, tmpl, t0: number, timeScale: number?, scale: number?, rep: number?)
	local ts = timeScale or 1
	local self = setmetatable({
		name = name,
		tm = tmpl,
		t0 = t0,
		ts = ts,
		scale = scale or 1,
		rep = rep or 1,
		block = tmpl.duration * ts,
		doneUntil = t0 - 1e-9,
	}, Reaction)
	self.dur = self.block * self.rep
	return self
end

function Reaction:has(channel: string): boolean
	return self.tm.tracks[channel] ~= nil
end

function Reaction:channel(channel: string, t: number): number
	local keys = self.tm.tracks[channel]
	if keys == nil then
		return 0
	end
	local u = t - self.t0
	if u < 0 or u > self.dur then
		return 0
	end
	local b = math.min(self.rep - 1, math.floor(u / self.block))
	return Maths.trackValue(keys, (u - b * self.block) / self.ts) * self.scale
end

-- markers {name} and impulses {{chain, amount}} whose times fall in (doneUntil, t]
function Reaction:events(t: number)
	local ms, imps = {}, {}
	for b = 0, self.rep - 1 do
		local base = self.t0 + b * self.block
		for _, m in self.tm.markers or {} do
			local at = base + m[1] * self.ts
			if self.doneUntil < at and at <= t then
				table.insert(ms, m[2])
			end
		end
		for _, imp in self.tm.impulses or {} do
			local at = base + imp[1] * self.ts
			if self.doneUntil < at and at <= t then
				table.insert(imps, { imp[2], imp[3] * self.scale })
			end
		end
	end
	self.doneUntil = math.max(self.doneUntil, t)
	return ms, imps
end

Parts.Reaction = Reaction

---------------------------------------------------------------- Legs: a real knee, planar 2-bone solve
local function legAng(dz: number, dy: number): number
	return math.atan2(-dz, -dy) -- 0 = straight down, + = foot back (a + pitch turn)
end

local LegK = {}
LegK.__index = LegK

function LegK.new(d, bones)
	local h, k, a = bones[d.hip].pivot, bones[d.knee].pivot, bones[d.ankle].pivot
	local v1z, v1y = k[3] - h[3], k[2] - h[2]
	local v2z, v2y = a[3] - k[3], a[2] - k[2]
	local self = setmetatable({ d = d, hip = h, knee = k, ankle = a }, LegK)
	self.L1 = math.sqrt(v1z * v1z + v1y * v1y)
	self.L2 = math.sqrt(v2z * v2z + v2y * v2y)
	self.al1 = legAng(v1z, v1y)
	self.al2 = legAng(v2z, v2y)
	self.g0 = self.al2 - self.al1
	self.sgn = d.kneeSign or (if self.g0 < 0 then -1 else 1)
	self.Lmax = self.L1 + self.L2
	self.drop = d.footDrop
	self.x = a[1]
	return self
end

function LegK:ik(dz: number, dy: number, bodyXRot: number): (number, number, number)
	local dd = math.min(math.sqrt(dz * dz + dy * dy), self.Lmax * 0.9999)
	local cg = (dd * dd - self.L1 ^ 2 - self.L2 ^ 2) / (2 * self.L1 * self.L2)
	local g = self.sgn * math.acos(math.clamp(cg, -1, 1))
	local beta = math.atan2(self.L2 * math.sin(g), self.L1 + self.L2 * math.cos(g))
	local th = legAng(dz, dy) - beta - self.al1
	local tk = g - self.g0
	local ta = -(th + tk) - bodyXRot
	return th, tk, ta
end

Parts.LegK = LegK

---------------------------------------------------------------- Legs type "A": a rigid shank (one hip hinge, no knee)
-- The ankle keeps the sole level in pitch. The pin is the ground under the ankle, as for LegK. Alien:waddle hangs the
-- body from the planted foot.
local LegA = {}
LegA.__index = LegA

function LegA.new(d, bones)
	local h, a = bones[d.hip].pivot, bones[d.ankle].pivot
	local uz, uy = a[3] - h[3], a[2] - h[2]
	local self = setmetatable({ d = d, hip = h, ankle = a, hipV = Vector3.new(h[1], h[2], h[3]) }, LegA)
	self.L = math.sqrt(uz * uz + uy * uy) -- hip pivot to ankle pivot: the rigid part when the ankle turns
	self.al1 = legAng(uz, uy)
	self.ux = a[1] - h[1]
	self.drop = d.footDrop -- ankle pivot height over a level sole
	self.x = a[1]
	self.side = if a[1] >= 0 then 1 else -1 -- the outer sole edge is on this side (+X = the model's left)
	self.shw = d.soleHalfWidth
	self.soleDz = (d.soleZ or a[3]) - a[3] -- the middle of the sole's edge, ahead of the ankle
	local hb = bones[d.hip]
	self.lo, self.hi = math.rad(hb.lo - hb.rest), math.rad(hb.hi - hb.rest)
	return self
end

-- how far ahead of or behind its rest spot a planted foot can be with the hip inside f of its range
function LegA:reach(f: number): number
	local sa = self.L * math.sin(self.al1)
	local back = self.L * math.sin(f * self.hi + self.al1) - sa
	local ahead = sa - self.L * math.sin(f * self.lo + self.al1)
	return math.max(0, math.min(back, ahead))
end

-- the untilted leg angle that puts the ankle dz behind the hip: asin(dz / L), less the rest lean
function LegA:angle(dz: number): number
	return math.asin(math.clamp(dz / self.L, -1, 1)) - self.al1
end

function LegA:clamp(th: number): number
	return math.max(self.lo, math.min(self.hi, th))
end

-- the ankle with the hip at h and the untilted leg angle a (radians)
function LegA:ankleAt(h: Vector3, a: number): Vector3
	return Vector3.new(h.X + self.ux, h.Y - self.L * math.cos(a + self.al1), h.Z - self.L * math.sin(a + self.al1))
end

Parts.LegA = LegA

---------------------------------------------------------------- Gait: distance phase, pinned feet, fixed swing time
-- Bipeds turn in place about the stance foot. Type "A" (rigid shanks, two legs): see Alien:waddle.
local Gait = {}
Gait.__index = Gait

function Gait.new(row, rar)
	local L = row.legs
	local self = setmetatable({}, Gait)
	self.w = L.walk
	self.typeA = L.type == "A"
	self.legs = {}
	for _, d in L.list do
		table.insert(self.legs, if self.typeA then LegA.new(d, row.bones) else LegK.new(d, row.bones))
	end
	assert(not self.typeA or #self.legs == 2, "AliveKit: legs type A is the two-legged waddle")
	self.biped = L.biped or false
	self.halflife = rar.speedHalfLife
	self.S, self.Tsw, self.apex = self.w.stride, self.w.swing, self.w.apex or 0
	-- how far ahead or behind the hip a planted foot can be: the legs' reach (walk.reach of full stretch)
	local reach = self.w.reach or 0.995
	self.halfReach = math.huge
	if self.typeA then -- rigid shanks: walk.reach of the hip range both hips share
		local lo, hi = -math.huge, math.huge
		for _, lg in self.legs do
			lo, hi = math.max(lo, lg.lo), math.min(hi, lg.hi)
		end
		for _, lg in self.legs do
			lg.lo, lg.hi = lo, hi
			self.halfReach = math.min(self.halfReach, lg:reach(reach))
		end
		self.fullV = 0.5 * self.w.speed -- below this speed the steps shorten, to nothing at a stop
	else
		for _, lg in self.legs do
			local h = (reach * lg.Lmax) ^ 2 - (lg.hip[2] - lg.drop) ^ 2
			self.halfReach = math.min(self.halfReach, math.sqrt(math.max(0, h)))
		end
	end
	self.active = false
	self.X, self.Z, self.yaw = 0, 0, 0
	self.v, self.vs = 0, 0
	self.phase = 0
	self.st = {}
	for _, lg in self.legs do
		table.insert(self.st, { state = "stance", pin = nil, t = 0, z0 = 0, cnt = math.floor(-lg.d.offset) })
	end
	self.air = false
	return self
end

function Gait:toWorld(xb: number, zb: number): (number, number)
	local c, s = math.cos(self.yaw), math.sin(self.yaw)
	return self.X + xb * c + zb * s, self.Z - xb * s + zb * c
end

function Gait:toBody(px: number, pz: number): (number, number)
	local c, s = math.cos(self.yaw), math.sin(self.yaw)
	local rx, rz = px - self.X, pz - self.Z
	return rx * c - rz * s, rx * s + rz * c
end

function Gait:plantAll()
	for i, lg in self.legs do
		local s = self.st[i]
		s.state = "stance"
		local x, z = self:toWorld(lg.x, lg.ankle[3])
		s.pin = { x, z }
	end
end

-- distance per cycle: the row's stride, shortened so a planted foot never goes past the legs' reach
function Gait:stride(): number
	if self.typeA then
		return math.max(0.05, math.min(self.S, 2 * self:halfSweep() + self.v * self.Tsw))
	end
	return math.max(0.05, math.min(self.S, 2 * self.halfReach + self.v * self.Tsw))
end

function Gait:halfSweep(): number
	if self.typeA then -- rigid hips: the steps shorten smoothly as it slows (no jump in a swing's target)
		return math.min(self.halfReach, math.max(0, (self.S - self.v * self.Tsw) / 2)) * math.min(1, self.v / self.fullV)
	end
	if self.v < 0.05 then
		return 0
	end
	return math.min(self.halfReach, math.max(0, (self:stride() - self.v * self.Tsw) / 2))
end

-- advance the root and the feet; turnRateReq in degrees a second (bipeds turn in place). Returns markers.
function Gait:step(dt: number, vGoal: number, turnRateReq: number)
	local ev = {}
	local v0 = self.v
	self.v, self.vs = Maths.springCd(self.v, self.vs, vGoal, self.halflife, dt)
	if self.v < 0 then
		self.v, self.vs = 0, 0
	end
	local dist = 0.5 * (v0 + self.v) * dt
	self.X += math.sin(self.yaw) * dist
	self.Z += math.cos(self.yaw) * dist
	local turning = math.abs(turnRateReq) > 1e-3 and self.biped
	local turnDist = if turning then math.abs(math.rad(turnRateReq)) * self.w.turnRadius * dt else 0
	local active = self.v >= 0.05 or turning
	if active and not self.active and not self.air then
		local allDown, nxt = true, math.huge
		for i, s in self.st do
			allDown = allDown and s.state == "stance"
			nxt = math.min(nxt, s.cnt + 1 + self.legs[i].d.offset)
		end
		if allDown then -- a start from standing: the first foot lifts at once (its next lift event, less 3 %)
			self.phase = math.max(self.phase, nxt - 0.03)
		end
	end
	self.active = active
	if self.typeA then -- its stride shrinks to nothing at a stop, so a turn in place steps at the full reach
		local turnStride = math.max(0.05, math.min(self.S, 2 * self.halfReach + self.v * self.Tsw))
		self.phase += dist / self:stride() + turnDist / turnStride
	else
		self.phase += (dist + turnDist) / self:stride()
	end
	if self.air then
		return ev
	end
	local stance = {}
	for i, s in self.st do
		if s.state ~= "swing" then
			table.insert(stance, i)
		end
	end
	if turning and #stance == 1 then -- single support: yaw about the stance pin
		local dyaw = math.rad(turnRateReq) * dt * 2
		local st = self.st[stance[1]]
		local px, pz = st.pin[1], st.pin[2]
		if self.typeA then -- a rigid foot pivots on the middle of its outer sole edge
			local lg = self.legs[stance[1]]
			local xb, zb = self:toBody(px, pz)
			px, pz = self:toWorld(xb + lg.side * lg.shw, zb + lg.soleDz)
		end
		local c, s = math.cos(dyaw), math.sin(dyaw)
		local rx, rz = self.X - px, self.Z - pz
		self.X, self.Z = px + rx * c + rz * s, pz - rx * s + rz * c
		if self.typeA then -- the pin turns with its foot about that edge
			local qx, qz = st.pin[1] - px, st.pin[2] - pz
			st.pin = { px + qx * c + qz * s, pz - qx * s + qz * c }
		end
		self.yaw += dyaw
	end
	local order = {}
	if self.typeA then
		-- a rigid hip has no range past its reach: a planted foot that would pass it next frame lifts now (when the
		-- other foot is down or lands this frame; landings go first)
		local allDown = true
		for i, s in self.st do
			if s.state == "swing" then
				table.insert(order, i)
				allDown = allDown and s.t + dt >= self.Tsw
			end
		end
		for i, s in self.st do
			if s.state ~= "swing" then
				table.insert(order, i)
			end
		end
		if allDown then
			for i, lg in self.legs do
				local s = self.st[i]
				if s.state == "stance" then
					local _, zb = self:toBody(s.pin[1], s.pin[2])
					if zb - self.v * dt < lg.ankle[3] - self.halfReach then
						self.phase = math.max(self.phase, s.cnt + 1 + lg.d.offset + 1e-9)
						break
					end
				end
			end
		end
	else
		for i = 1, #self.legs do
			order[i] = i
		end
	end
	for _, i in order do
		local lg, s = self.legs[i], self.st[i]
		local c = math.floor(self.phase - lg.d.offset)
		if c > s.cnt then
			local othersDown = true
			for j, o in self.st do
				if j ~= i and o.state ~= "stance" then
					othersDown = false
				end
			end
			local lift = s.state == "stance" and (othersDown or not self.biped)
			if lift or not (self.typeA and s.state == "stance") then -- type A retries a blocked lift
				s.cnt = c
			end
			if lift then
				local _, zb = self:toBody(s.pin[1], s.pin[2])
				s.state, s.t, s.z0 = "swing", 0, zb
			end
		end
		if s.state == "swing" then
			s.t += dt
			if s.t >= self.Tsw then
				s.state = "stance"
				local x, z = self:toWorld(lg.x, lg.ankle[3] + self:halfSweep())
				s.pin = { x, z }
				table.insert(ev, "FootDown_" .. lg.d.name)
			end
		end
	end
	return ev
end

-- per leg: { ground target in the yaw-only frame on the ground, hang point in the tilted body frame (the ankle's
-- rest spot under the hip) }. Airborne feet use the hang point (Alien.step).
function Gait:footTargets()
	local out = {}
	for i, lg in self.legs do
		local s = self.st[i]
		local hang = Vector3.new(lg.x, lg.ankle[2], lg.ankle[3])
		if s.state == "swing" then
			local sn = math.min(1, s.t / self.Tsw)
			local zt = lg.ankle[3] + self:halfSweep()
			local z
			if self.typeA then
				-- a smoothstep (the round-3 waddle): a Hermite with world-still ends carries the foot about 0.02
				-- studs past the stance's ends, and a rigid hip has no range left for that
				z = s.z0 + (zt - s.z0) * sn * sn * (3 - 2 * sn)
			else
				local m = -self.v * self.Tsw
				local h00, h10 = 2 * sn ^ 3 - 3 * sn ^ 2 + 1, sn ^ 3 - 2 * sn ^ 2 + sn
				local h01, h11 = -2 * sn ^ 3 + 3 * sn ^ 2, sn ^ 3 - sn ^ 2
				z = h00 * s.z0 + h10 * m + h01 * zt + h11 * m
			end
			table.insert(out, { Vector3.new(lg.x, lg.drop + self.apex * math.sin(math.pi * sn), z), hang })
		else
			local xb, zb = self:toBody(s.pin[1], s.pin[2])
			table.insert(out, { Vector3.new(xb, lg.drop, zb), hang })
		end
	end
	return out
end

Parts.Gait = Gait

---------------------------------------------------------------- LOD: who is fully alive this frame
-- dists[i] studs to the camera; returns per alien "full", "mid", "rest" or "off"
function Parts.lodTiers(dists: { number }, onScreen: { boolean }, cfg): { string }
	local order = {}
	for i = 1, #dists do
		order[i] = i
	end
	table.sort(order, function(a, b)
		return dists[a] < dists[b]
	end)
	local out, nFull = {}, 0
	for _, i in order do
		if not onScreen[i] then
			out[i] = "off"
		elseif dists[i] <= cfg.full and nFull < cfg.cap then
			out[i] = "full"
			nFull += 1
		elseif dists[i] <= cfg.mid then
			out[i] = "mid"
		else
			out[i] = "rest"
		end
	end
	return out
end

return Parts
