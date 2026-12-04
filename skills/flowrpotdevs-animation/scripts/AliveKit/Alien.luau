--!nonstrict
-- AliveKit Alien: every layer of one creature in one step (loops, reactions and breaks, sleep, body, pinned legs,
-- look-at, spring chains, blink). Pure: no Instances, so a Lune spec can drive it.
-- Works in WORLD studs: `base` is the model's file frame in the world (+Y up, +Z its front, +X its left).
-- world = { players = {{id = string, pos = Vector3}}, aliens = {{id = string, pos = Vector3}}, self = this creature's id
-- in aliens (skipped), speed = number? }
-- NOT RUN in Roblox: not type-checked, linted or played. The maths follows a Python mirror whose numbers were measured
-- (the mirror is not included). The rigid-shank waddle (Alien:waddle) was checked against that mirror by reading only.

local Maths = require(script.Parent.Maths)
local Parts = require(script.Parent.Parts)

local ease, softLimit, springCd = Maths.ease, Maths.softLimit, Maths.springCd

local function v3(t): Vector3
	return Vector3.new(t[1], t[2], t[3])
end

local Alien = {}
Alien.__index = Alien

-- rows = { shared = ..., rarity = ..., reactions = ... }; opts = { seed, t0, sleepAfter, base }
function Alien.new(row, rows, opts)
	opts = opts or {}
	local seed = opts.seed or 1
	local t0 = opts.t0 or 0
	local shared = rows.shared
	local self = setmetatable({}, Alien)
	self.row, self.sh = row, shared
	self.rar = rows.rarity[row.rarity]
	self.rx = rows.reactions[self.rar.weight]
	self.rng = Maths.Rng.new(seed)
	self.rngBlink = Maths.Rng.new(seed * 7919 + 1)
	self.rngLook = Maths.Rng.new(seed * 7919 + 2)
	self.rngBreak = Maths.Rng.new(seed * 7919 + 3)
	self.rngSleep = Maths.Rng.new(seed * 7919 + 4)
	local P = shared.periods
	local bases = {}
	for i, lp in row.loops do
		bases[i] = P[lp.base]
	end
	local frames = Maths.pickPeriods(bases, row.size, P, 60)
	self.periods, self.phase = {}, {}
	for i, lp in row.loops do
		self.periods[lp.name] = frames[i] / 60
	end
	for _, lp in row.loops do
		self.phase[lp.name] = self.rng:uniform(0, 1)
	end
	self.chains, self.chainOf = {}, {}
	local ch = shared.chain
	for cname, c in row.chains or {} do
		self.chains[cname] = { c = c, ch = Maths.Chain.new(#c.links, ch.freq, ch.damping) }
		for i, b in c.links do
			self.chainOf[b] = { cname, i }
		end
		if c.mirror then
			local m = table.clone(c)
			m.links = c.mirror
			m.lag = (c.mirrorLagFrames or 0) / 60
			self.chains[cname .. "#m"] = { c = m, ch = Maths.Chain.new(#m.links, ch.freq, ch.damping) }
			for i, b in m.links do
				self.chainOf[b] = { cname .. "#m", i }
			end
		end
	end
	self.chainBuf = {}
	self.pendingImp = {}
	self.blink = Parts.Blink.new(shared.blink, self.rngBlink, t0)
	self.gait = if row.legs.mode == "pinned" then Parts.Gait.new(row, self.rar) else nil
	if self.gait then
		self.gait:plantAll()
	end
	-- legs type "A" (Alien:waddle): the support foot, the hip angles, the ground offset and roll, the take-off pose
	self.support, self.aTh, self.aW, self.aLaunch = 1, { 0, 0 }, { t = Vector3.zero, phi = 0 }, nil
	self.lookPivot = v3(row.look.pivot)
	self.tiltPivot = v3(row.body.tiltPivot)
	self.rearPivot = v3(row.body.rearPivot)
	self.base = opts.base or CFrame.identity
	self.M = CFrame.identity
	self.body = self.base
	self.lookCur, self.lookSince, self.seen = nil, t0, {}
	self.driftPt, self.driftNext = nil, t0
	self.yaw, self.yawV, self.pitch, self.pitchV = 0, 0, 0, 0
	self.turnReqDeg = 0
	self.hangXZ, self.lastPb, self.launchPb, self.wasAir, self.airT = {}, {}, {}, false, 0
	self.reaction, self.brk, self.lastBreak = nil, nil, nil
	self.nextBreak = t0 + self.rngBreak:uniform(shared.breaks.rollMin, shared.breaks.rollMax)
	self.startles = {}
	self.idleSince = t0
	local S = shared.sleep
	self.sleepAfter = opts.sleepAfter or self.rngSleep:uniform(S.idleMin, S.idleMax)
	self.asleep, self.sleepLv, self.nodLv = false, 0, 0
	self.t = t0
	self.markers = {} -- pending markers: from game events between steps, and from this step
	self.junk, self.nJunk = {}, 0
	return self
end

---------------------------------------------------------------- events from the game
function Alien:junkLanded(pos: Vector3, t: number?)
	t = t or self.t
	self.nJunk += 1
	local id = "junk:" .. self.nJunk
	table.insert(self.junk, { id, pos, t })
	local r = self.sh.startle.range
	local head = self.body * self.lookPivot
	local bp = self.body.Position
	local flat = Vector3.new(pos.X - bp.X, 0, pos.Z - bp.Z).Magnitude
	if (pos - head).Magnitude <= r or flat <= r then
		self:react("startle", t, id)
	end
end

function Alien:collected(t: number?)
	self:react("happyHop", t or self.t)
end

function Alien:react(kind: string, t: number, subject: string?)
	self.idleSince = t
	if self.asleep then
		self:wake(t)
	end
	local scale = 1
	if kind == "startle" then
		local win = self.sh.startle
		local keep = {}
		for _, x in self.startles do
			if t - x < win.repeatWindow then
				table.insert(keep, x)
			end
		end
		table.insert(keep, t)
		self.startles = keep
		if #keep >= win.repeatCount then
			scale = win.repeatScale
		end
	end
	local rep = if kind == "happyHop" then (self.rar.hops or 1) else 1
	self.reaction = Parts.Reaction.new(kind, self.rx[kind], t, self.rar.timeScale or 1, scale, rep)
	self.brk = nil
	if subject then
		self.lookCur, self.lookSince = subject, t
		table.insert(self.markers, "LookStart")
	end
end

function Alien:wake(t: number)
	if self.asleep then
		self.asleep = false
		table.insert(self.markers, "SleepEnd")
		self.idleSince = t
	end
end

-- LOD: time passes, nothing is integrated; the chains re-seed when the alien is stepped again (no pop)
function Alien:skip(dt: number)
	self.t += dt
	for _, cc in self.chains do
		cc.ch.started = false
	end
end

---------------------------------------------------------------- look-at
function Alien:newDrift(t: number, wide: boolean?)
	local L, lk = self.sh.lookAt, self.row.look
	local lim = math.max(lk.yawLimit, 5) * (if wide then 1.6 else 1)
	local a = math.rad(self.rngLook:uniform(-lim, lim))
	local e = math.rad(self.rngLook:uniform(-lk.pitchDown, math.max(lk.pitchUp, 0)) * 0.7)
	local p, r = lk.pivot, 12
	self.driftPt = Vector3.new(p[1] + r * math.sin(a) * math.cos(e), p[2] + r * math.sin(e), p[3] + r * math.cos(a) * math.cos(e))
	self.driftNext = t + self.rngLook:uniform(L.driftMin, L.driftMax)
end

function Alien:candidates(t: number, world)
	local L = self.sh.lookAt
	local head = self.body * self.lookPivot
	local out = {}
	for _, p in world.players or {} do
		local d = (p.pos - head).Magnitude
		if d < L.playerRange then
			table.insert(out, { p.id, L.playerScore * (1 - d / L.playerRange), p.pos })
		end
	end
	local keep = {}
	for _, j in self.junk do
		local sc = L.junkScore * 0.5 ^ ((t - j[3]) / L.junkHalfLife)
		if sc >= 1 then
			table.insert(keep, j)
			if (j[2] - head).Magnitude <= L.junkRange or j[1] == self.lookCur then
				table.insert(out, { j[1], sc, j[2] })
			end
		end
	end
	self.junk = keep
	for _, p in world.aliens or {} do -- one shared list of every alien: skip this one
		if p.id ~= world.self and (p.pos - head).Magnitude <= L.alienRange then
			table.insert(out, { p.id, L.alienScore, p.pos })
		end
	end
	if self.driftPt == nil or t >= self.driftNext then
		self:newDrift(t)
	end
	table.insert(out, { "drift", L.driftScore, self.body * self.driftPt })
	return out
end

function Alien:switch(t: number, new: string?)
	local old = self.lookCur
	if old and old ~= "drift" and (new == "drift" or new == nil) then
		table.insert(self.markers, "LookEnd")
	end
	if new and new ~= "drift" and new ~= old then
		table.insert(self.markers, "LookStart")
	end
	self.lookCur, self.lookSince = new, t
end

function Alien:choose(t: number, cands): Vector3
	local L = self.sh.lookAt
	local score, order = {}, {}
	for _, c in cands do
		local cid, sc = c[1], c[2]
		if cid ~= self.lookCur and (self.seen[cid] or -1) > t then
			sc *= L.seenFactor
		end
		if score[cid] == nil then
			table.insert(order, cid)
		end
		score[cid] = { sc, c[3] }
	end
	local best, bestSc = nil, -math.huge
	for _, cid in order do
		if score[cid][1] > bestSc then
			best, bestSc = cid, score[cid][1]
		end
	end
	local cur = self.lookCur
	if cur ~= nil and score[cur] == nil then
		cur = nil
	end
	if cur == nil then
		self:switch(t, best)
	elseif best ~= cur and t - self.lookSince >= L.minDwell and score[best][1] > score[cur][1] * (1 + L.switchMargin) then
		self.seen[cur] = t + L.seenFor
		self:switch(t, best)
	end
	return score[self.lookCur][2]
end

---------------------------------------------------------------- legs type "A": the body hangs from the planted foot
-- Rigid shanks, two legs (the waddle). On the ground the support foot (the planted one; the same one while both are
-- down) stays pinned with its sole level in pitch, and its hip angle comes from the pin, asin(dz / L). The body rolls
-- about that sole's edge by the roll that sets the other sole on the ground (all through a double support and at
-- both ends of a swing), plus walk.roll x sin(pi x swing progress) toward the support foot, so the swing foot lifts
-- about track x sin(roll). The swing hip follows the swing's z. A rigid biped cannot roll or rise with its feet down,
-- so the loops' and reactions' roll and rise do not move it on the ground (the chains see the body's real roll); in
-- the air the rise plays, the legs ease to rest and the ground roll eases out. Returns the root frame; adds the hip
-- and ankle angles.
function Alien:waddle(g, body, _B, X0: number, Z0: number, yaw: number, add, dt: number): CFrame
	local lp, lr = math.rad(body.pitch), math.rad(body.rear)
	local bxr = -(lp + lr)
	local Ct = Maths.about(self.tiltPivot, CFrame.Angles(-lp, 0, 0)) * Maths.about(self.rearPivot, CFrame.Angles(-lr, 0, 0))
	local Myaw = CFrame.new(X0, 0, Z0) * CFrame.Angles(0, yaw, 0)
	local M, phi
	if g.air then
		if not self.wasAir then -- take-off: ease out of the last ground pose
			self.aLaunch, self.airT = { th = table.clone(self.aTh), t = self.aW.t, phi = self.aW.phi }, 0
		end
		self.airT += dt
		local w = ease("sineInOut", math.min(1, self.airT / self.sh.feet.airBlend))
		local L0 = self.aLaunch
		phi = (1 - w) * L0.phi
		M = Myaw * CFrame.new(L0.t * (1 - w)) * CFrame.Angles(0, 0, phi) * Ct * CFrame.new(0, body.rise, 0)
		for i, lg in g.legs do
			self.aTh[i] = (1 - w) * L0.th[i]
			local wa = M * lg:ankleAt(lg.hipV, self.aTh[i])
			self.hangXZ[i] = { wa.X, wa.Z }
		end
	else
		local st = g.st
		if st[self.support].state == "swing" and st[3 - self.support].state ~= "swing" then
			self.support = 3 - self.support
		end
		local k, o = self.support, 3 - self.support
		local ls, lo = g.legs[k], g.legs[o]
		local tg = g:footTargets()
		local hs, ho = Ct * ls.hipV, Ct * lo.hipV
		local ps = tg[k][1] -- the support pin in the yaw frame
		local ths = ls:clamp(ls:angle(hs.Z - ps.Z) - bxr)
		local as = ls:ankleAt(hs, ths + bxr)
		local tz = ps.Z - as.Z -- 0 unless the hip range holds the support leg back
		local tho = lo:clamp(lo:angle(ho.Z - (tg[o][1].Z - tz)) - bxr)
		local ao = lo:ankleAt(ho, tho + bxr)
		local dx = ao.X - as.X
		local dy = (ao.Y - lo.drop) - (as.Y - ls.drop)
		local kx = if dx >= 0 then 1 else -1
		phi = -math.atan2(kx * dy, kx * dx) -- the roll that sets the other sole's low edge on the ground
		if st[o].state == "swing" then
			phi -= ls.side * math.rad(g.w.roll) * math.sin(math.pi * math.min(1, st[o].t / g.Tsw))
		end
		local sg = if phi > 0 then -1 elseif phi < 0 then 1 else ls.side -- the sole edge on the ground (+1: the +X one)
		local ex, ey = as.X + sg * ls.shw, as.Y - ls.drop
		local c, s = math.cos(phi), math.sin(phi)
		local t0 = Vector3.new(ps.X + sg * ls.shw - (c * ex - s * ey), -(s * ex + c * ey), tz)
		M = Myaw * CFrame.new(t0) * CFrame.Angles(0, 0, phi) * Ct
		if tz ~= 0 then -- held back by the support hip: so is the root (no jump later)
			g.X += math.sin(yaw) * tz
			g.Z += math.cos(yaw) * tz
		end
		self.aTh[k], self.aTh[o] = ths, tho
		self.aW = { t = t0, phi = phi }
		self.hangXZ = {}
	end
	for i, lg in g.legs do
		add[lg.d.hip] += math.deg(self.aTh[i])
		add[lg.d.ankle] += math.deg(-self.aTh[i] - bxr)
	end
	body.roll = math.deg(phi)
	return M
end

---------------------------------------------------------------- one frame
-- returns the pose: angles (rig.json degrees, rest included), lids (name -> shown), eyes (0 open .. 1 shut, for
-- rows with scaled eye boxes), markers fired this step, and the body frame (self.body, world)
function Alien:step(dt: number, world)
	local t = self.t + dt
	self.t = t
	local row, sh = self.row, self.sh
	local ms = self.markers
	local ang, add = {}, {}
	for b, v in row.bones do
		ang[b], add[b] = v.rest, 0
	end
	local body = { pitch = 0, roll = 0, rise = 0, rear = 0, shift = 0 }
	if self.reaction and t > self.reaction.t0 + self.reaction.dur then
		self.reaction = nil
	end
	if self.brk and t > self.brk.t0 + self.brk.dur then
		self.brk = nil
	end
	local R = self.reaction
	-- sleep: idle without a near player, junk or a reaction
	local S = sh.sleep
	local head0 = self.body * self.lookPivot
	local near = false
	for _, p in world.players or {} do
		if (p.pos - head0).Magnitude < S.wakeRange then
			near = true
			break
		end
	end
	if near or R then
		self.idleSince = t
		if self.asleep and near then
			self:wake(t)
		end
	end
	if not self.asleep and t - self.idleSince >= self.sleepAfter then
		self.asleep = true
		self.brk = nil
		table.insert(ms, "SleepStart")
	end
	if self.asleep then
		self.sleepLv = math.min(1, self.sleepLv + dt / S.close)
		self.nodLv = math.min(1, self.nodLv + dt / S.nod)
	else
		self.sleepLv = math.max(0, self.sleepLv - dt / S.wake)
		self.nodLv = math.max(0, self.nodLv - dt / S.wake)
	end
	local sl = ease("sineInOut", self.sleepLv)
	-- breaks: one at a time, never the same twice, never during a reaction or sleep
	if t >= self.nextBreak then
		self.nextBreak = t + self.rngBreak:uniform(sh.breaks.rollMin, sh.breaks.rollMax)
		if not R and not self.asleep and not self.brk then
			local pool = {}
			for _, b in row.breaks do
				if b ~= self.lastBreak then
					table.insert(pool, b)
				end
			end
			if #pool == 0 then -- a one-break row repeats it
				pool = table.clone(row.breaks)
			end
			if #pool > 0 then
				local pick = pool[(math.floor(self.rngBreak:uniform(0, #pool)) % #pool) + 1]
				self.lastBreak = pick
				if pick == "glance" then
					self:newDrift(t, true)
				elseif self.rx[pick] then
					self.brk = Parts.Reaction.new(pick, self.rx[pick], t, self.rar.timeScale or 1)
				end
			end
		end
	end
	-- 1. never-still loops (breath slows in sleep)
	local rate = 1 + (S.breathRate - 1) * sl
	local chainOff = {}
	for cname, cc in self.chains do
		local z = {}
		for i = 1, cc.ch.n do
			z[i] = 0
		end
		chainOff[cname] = z
	end
	for _, lp in row.loops do
		local per = self.periods[lp.name]
		local r = if lp.name == "breath" then rate else 1
		local old = self.phase[lp.name]
		local new = old + dt * r / per
		for _, m in lp.markers or {} do
			if math.floor(old - m[1]) < math.floor(new - m[1]) then
				table.insert(ms, m[2])
			end
		end
		self.phase[lp.name] = new
		for _, d in lp.drive do
			local target = d[1]
			local v = d[2] * Maths.loopShape(lp.shape, new - d[3] / 60 / per)
			if string.sub(target, 1, 5) == "body." then
				local k = string.sub(target, 6)
				body[k] += v
			elseif self.chainOf[target] then
				local c = self.chainOf[target]
				chainOff[c[1]][c[2]] += v
			else
				add[target] += v
			end
		end
	end
	-- 2. reactions and breaks (channels mapped through the species row)
	local B = row.body
	local playing = {}
	if R then
		table.insert(playing, R)
	end
	if self.brk then
		table.insert(playing, self.brk)
	end
	for _, X in playing do
		local got, imps = X:events(t)
		for _, m in got do
			table.insert(ms, m)
		end
		for _, im in imps do
			table.insert(self.pendingImp, { t, im[1], im[2] })
			local mir = self.chains[im[1] .. "#m"]
			if mir then
				table.insert(self.pendingImp, { t + (mir.c.lag or 0), im[1] .. "#m", im[2] })
			end
		end
		for chname, maps in row.channels do
			if X:has(chname) then
				for _, mp in maps do
					local v = X:channel(chname, t - mp[3] / 60) * mp[2]
					local c = self.chainOf[mp[1]]
					if c then
						chainOff[c[1]][c[2]] += v
					else
						add[mp[1]] += v
					end
				end
			end
		end
		body.pitch += X:channel("body.pitch", t)
		body.rise += X:channel("body.rise", t) * B.rise
		body.rear += X:channel("body.rear", t) * B.rear
		body.roll += X:channel("body.shift", t) * B.shift
	end
	-- 3. sleep pose
	local nod = ease("sineInOut", self.nodLv)
	for _, e in row.sleep.nod do
		add[e[1]] += e[2] * nod
	end
	for _, e in row.sleep.brows do
		add[e[1]] += e[2] * sl
	end
	-- 4. the body: limits, then the walk (if any) and the root frame
	body.pitch = softLimit(body.pitch, -B.pitchLimit, B.pitchLimit)
	body.roll = softLimit(body.roll, -B.rollLimit, B.rollLimit)
	local g = self.gait
	local yaw, X0, Z0 = 0, 0, 0
	if g then
		local air = if R then R:channel("feet.air", t) >= 0.5 else false
		if g.air and not air then -- land where the feet hang: no slide, no pop
			for i, st in g.st do
				st.state = "stance"
				st.pin = self.hangXZ[i] or st.pin
			end
		end
		g.air = air
		local turnReq = 0
		if self.turnReqDeg ~= 0 and not air then
			local lim = g.w.turnRate
			turnReq = math.min(lim, math.max(-lim, self.turnReqDeg * 6))
		end
		for _, e in g:step(dt, world.speed or 0, turnReq) do
			table.insert(ms, e)
		end
		yaw, X0, Z0 = g.yaw, g.X, g.Z
	end
	local Myaw = CFrame.new(X0, 0, Z0) * CFrame.Angles(0, yaw, 0)
	local M
	if g and g.typeA then -- rigid shanks: the body hangs from the planted foot
		M = self:waddle(g, body, B, X0, Z0, yaw, add, dt)
	else
		M = Myaw
			* Maths.about(self.tiltPivot, CFrame.Angles(-math.rad(body.pitch), 0, 0) * CFrame.Angles(0, 0, math.rad(body.roll)))
			* Maths.about(self.rearPivot, CFrame.Angles(-math.rad(body.rear), 0, 0))
			* CFrame.new(0, body.rise, 0)
	end
	self.M = M
	self.body = self.base * M
	local bodyXRot = -math.rad(body.pitch + body.rear)
	-- 5. legs (pinned feet, solved in the body frame)
	if g and not g.typeA then
		local F = sh.feet
		local fromYaw = M:Inverse() * Myaw -- yaw-only ground frame -> tilted body frame
		local toYaw = fromYaw:Inverse()
		if g.air and not self.wasAir then -- take-off: the feet start from their last ground pose
			self.launchPb, self.airT = table.clone(self.lastPb), 0
		end
		if g.air then
			self.airT += dt
		end
		local w = if g.air then ease("sineInOut", math.min(1, self.airT / F.airBlend)) else 0
		for i, ft in g:footTargets() do
			local lg = g.legs[i]
			local pb
			if g.air then -- hang under the hip, tucked by height off the ground, never below it
				local hy = toYaw * ft[2]
				local tuck = F.tuck * math.clamp((hy.Y - lg.drop) / F.tuckHeight, 0, 1)
				local hb = fromYaw * Vector3.new(hy.X, hy.Y + tuck, hy.Z)
				local my = toYaw * (self.launchPb[i] or hb):Lerp(hb, w)
				my = Vector3.new(my.X, math.max(lg.drop, my.Y), my.Z)
				pb = fromYaw * my
				local wx = Myaw * my
				self.hangXZ[i] = { wx.X, wx.Z }
			else
				pb = fromYaw * ft[1]
				self.hangXZ[i] = nil
			end
			self.lastPb[i] = pb
			local th, tk, ta = lg:ik(pb.Z - lg.hip[3], pb.Y - lg.hip[2], bodyXRot)
			add[lg.d.hip] += math.deg(th)
			add[lg.d.knee] += math.deg(tk)
			add[lg.d.ankle] += math.deg(ta)
		end
	end
	if g then
		self.wasAir = g.air
	end
	-- 6. look-at (aim springs; limits; bipeds turn the body when the aim is past the limit)
	local lk = row.look
	local cands = self:candidates(t, world)
	local yawGoal, pitchGoal = 0, 0
	if not self.asleep then
		local tpos = self:choose(t, cands)
		local loc = self.body:PointToObjectSpace(tpos) - self.lookPivot
		yawGoal = math.deg(math.atan2(loc.X, loc.Z))
		pitchGoal = math.deg(math.atan2(loc.Y, math.sqrt(loc.X * loc.X + loc.Z * loc.Z)))
	end
	local yawLim = softLimit(yawGoal, -lk.yawLimit, lk.yawLimit)
	self.turnReqDeg = 0
	if lk.bodyTurn == "turnInPlace" and g and math.abs(yawGoal - yawLim) > 2 then
		self.turnReqDeg = yawGoal - yawLim
	end
	yawGoal = yawLim
	pitchGoal = if #lk.pitch > 0 then softLimit(pitchGoal, -lk.pitchDown, lk.pitchUp) else 0
	local snap = if R then R:channel("look.snap", t) else 0
	local hl = if snap >= 0.5 then sh.lookAt.snapHalfLife else lk.halfLife
	self.yaw, self.yawV = springCd(self.yaw, self.yawV, yawGoal, hl, dt)
	self.pitch, self.pitchV = springCd(self.pitch, self.pitchV, pitchGoal, hl, dt)
	for _, e in lk.yaw do
		add[e[1]] += e[2] * self.yaw
	end
	for _, e in lk.pitch do
		add[e[1]] += e[2] * self.pitch
	end
	-- 7. chains (springs, damping 0.6) and their impulses
	local later = {}
	for _, x in self.pendingImp do
		if x[1] <= t then
			local cc = self.chains[x[2]]
			if cc then
				cc.ch:impulse(x[3] * cc.c.impulse)
			end
		else
			table.insert(later, x)
		end
	end
	self.pendingImp = later
	local buf = self.chainBuf
	for cname, cc in self.chains do
		local c, chn = cc.c, cc.ch
		local drv = 0
		for _, d in c.driver do
			local src, k = d[1], d[2]
			if src == "body.yaw" then
				drv += k * math.deg(yaw)
			elseif src == "body.pitch" then
				drv += k * body.pitch
			elseif src == "body.roll" then
				drv += k * body.roll
			else
				drv += k * (ang[src] - row.bones[src].rest + add[src])
			end
		end
		if not chn.started then
			chn:reset(drv, chainOff[cname])
		end
		chn:step(drv, chainOff[cname], dt, buf)
		for i, b in c.links do
			add[b] += buf[i]
		end
	end
	-- 8. blink and lids (a lid shows only while it is closing or closed)
	self.blink:update(t, not self.asleep)
	local bl = row.blink
	local lid = math.max(self.blink:value(t), sl)
	local lids = {}
	for _, lname in bl.lids or {} do
		if lid > 1e-3 then
			ang[lname] = bl.open + (bl.closed - bl.open) * lid
			lids[lname] = true
		else
			ang[lname] = bl.hidden
			lids[lname] = false
		end
		add[lname] = 0
	end
	for _, e in bl.brows or {} do
		add[e[1]] += e[2] * math.max(self.blink:value(t - e[3] / 60), sl * 0.5)
	end
	-- 9. sum and clamp every joint into its row range (a hard clamp: a rest may sit on a range end)
	for b, v in row.bones do
		if lids[b] == nil then
			ang[b] = math.min(v.hi, math.max(v.lo, ang[b] + add[b]))
		end
	end
	self.markers = {}
	return {
		t = t,
		angles = ang,
		lids = lids,
		eyes = if bl.eyes then lid else nil,
		markers = ms,
		look = self.lookCur,
		asleep = self.asleep,
		reaction = if R then R.name elseif self.brk then self.brk.name else nil,
		bodyCh = body,
	}
end

return Alien
