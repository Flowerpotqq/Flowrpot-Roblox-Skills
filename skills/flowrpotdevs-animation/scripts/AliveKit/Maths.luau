--!nonstrict
-- AliveKit maths: the random stream, curves, springs, the spring chain and the loop periods.
-- Follows, line for line, the Python mirror the numbers were measured on (its Rng, ease, track_value, soft_limit,
-- spring_cd, spring_damped, Chain, pick_periods and loop_shape; the mirror is not included), so the measured numbers
-- hold in the game.
-- NOT RUN in Roblox: not type-checked, linted or played.

local Maths = {}

-- xorshift32: the same sequence as the Python Rng
local Rng = {}
Rng.__index = Rng

function Rng.new(seed: number)
	local s = bit32.band(math.floor(seed) % 4294967296, 0xFFFFFFFF)
	if s == 0 then
		s = 0x9E3779B9
	end
	return setmetatable({ s = s }, Rng)
end

function Rng:u32(): number
	local s = self.s
	s = bit32.bxor(s, bit32.lshift(s, 13))
	s = bit32.bxor(s, bit32.rshift(s, 17))
	s = bit32.bxor(s, bit32.lshift(s, 5))
	self.s = s
	return s
end

function Rng:uniform(a: number, b: number): number
	return a + (b - a) * (self:u32() / 4294967296)
end

Maths.Rng = Rng

function Maths.ease(name: string?, s: number): number
	if name == "quadIn" then
		return s * s
	elseif name == "quadOut" then
		return 1 - (1 - s) * (1 - s)
	elseif name == "sineInOut" then
		return 0.5 - 0.5 * math.cos(math.pi * s)
	end
	return s
end

-- keys: { {t, v, ease?, arcHeight?}, ... }; the ease shapes the segment ENDING at that key.
-- "hold" and "step" keep the previous value until the key's time.
function Maths.trackValue(keys, t: number): number
	if t <= keys[1][1] then
		return keys[1][2]
	end
	for i = 2, #keys do
		local k1 = keys[i]
		if t < k1[1] then
			local k0 = keys[i - 1]
			local e = k1[3] or "linear"
			if e == "hold" or e == "step" then
				return k0[2]
			end
			local s = (t - k0[1]) / (k1[1] - k0[1])
			if e == "arc" then
				return k0[2] + (k1[2] - k0[2]) * s + k1[4] * 4 * s * (1 - s)
			end
			return k0[2] + (k1[2] - k0[2]) * Maths.ease(e, s)
		end
	end
	return keys[#keys][2]
end

-- For aims and body tilts whose rest (0) is well inside the range. NOT for joint ranges.
function Maths.softLimit(x: number, lo: number, hi: number): number
	if hi - lo < 1e-6 then
		return lo
	end
	local knee = math.min(1, (hi - lo) * 0.25)
	local a, b = lo + knee, hi - knee
	if x > b then
		return b + knee * (1 - math.exp(-(x - b) / knee))
	elseif x < a then
		return a - knee * (1 - math.exp(-(a - x) / knee))
	end
	return x
end

-- critically damped spring, exact step (Holden)
function Maths.springCd(x: number, v: number, goal: number, halflife: number, dt: number): (number, number)
	local y = 2 * math.log(2) / math.max(halflife, 1e-5)
	local j0 = x - goal
	local j1 = v + j0 * y
	local e = math.exp(-y * dt)
	return e * (j0 + j1 * dt) + goal, e * (v - j1 * y * dt)
end

-- x'' = -w^2 (x - goal) - 2 zeta w x', exact for a goal held over dt (zeta < 1)
function Maths.springDamped(x: number, v: number, goal: number, freq: number, zeta: number, dt: number): (number, number)
	local w = 2 * math.pi * freq
	local a = zeta * w
	local wd = w * math.sqrt(math.max(1e-6, 1 - zeta * zeta))
	local x0 = x - goal
	local e = math.exp(-a * dt)
	local c, s = math.cos(wd * dt), math.sin(wd * dt)
	local B = (v + a * x0) / wd
	return e * (x0 * c + B * s) + goal, e * (v * c - (a * B + wd * x0) * s)
end

-- Model F (the chain model in references/alive.md, Springs): each link's WORLD angle springs to its parent's world angle plus an authored
-- offset; damping on the link's own rate. Joint angle = own world - parent world. Damping 0.6 for chains.
local Chain = {}
Chain.__index = Chain

function Chain.new(n: number, freq: number, zeta: number)
	local self = setmetatable({ n = n, freq = freq, zeta = zeta, psi = {}, vel = {}, started = false }, Chain)
	for i = 1, n do
		self.psi[i], self.vel[i] = 0, 0
	end
	return self
end

function Chain:reset(driver: number, offsets)
	local acc = driver
	for i = 1, self.n do
		acc += offsets[i]
		self.psi[i], self.vel[i] = acc, 0
	end
	self.started = true
end

function Chain:impulse(amount: number)
	self.vel[1] += amount
end

function Chain:step(driver: number, offsets, dt: number, out)
	local parent = driver
	for i = 1, self.n do
		self.psi[i], self.vel[i] = Maths.springDamped(self.psi[i], self.vel[i], parent + offsets[i], self.freq, self.zeta, dt)
		out[i] = self.psi[i] - parent
		parent = self.psi[i]
	end
	return out
end

Maths.Chain = Chain

-- loop periods: whole frames, no shared factor, no ratio within near (3 %) of 1:1, 1:2, 2:3 or 3:4
local function gcd(a: number, b: number): number
	while b ~= 0 do
		a, b = b, a % b
	end
	return a
end

local function periodsOk(a: number, b: number, near: number): boolean
	if gcd(a, b) ~= 1 then
		return false
	end
	local r = math.min(a, b) / math.max(a, b)
	for _, q in { 1, 0.5, 2 / 3, 0.75 } do
		if math.abs(r - q) <= near * q then
			return false
		end
	end
	return true
end

function Maths.pickPeriods(bases: { number }, size: number, cfg, fps: number): { number }
	local scale = math.sqrt(size / cfg.sizeRef)
	local chosen = {}
	for _, base in bases do
		local target = math.floor(base * scale * fps + 0.5)
		local got = nil
		for k = 0, 399 do
			local cands = if k == 0 then { target } else { target + k, target - k }
			for _, cand in cands do
				if cand >= 2 then
					local ok = true
					for _, c in chosen do
						if not periodsOk(cand, c, cfg.nearRatio) then
							ok = false
							break
						end
					end
					if ok then
						got = cand
						break
					end
				end
			end
			if got then
				break
			end
		end
		table.insert(chosen, got)
	end
	return chosen
end

function Maths.loopShape(shape: string, u: number): number
	u = u % 1
	if shape == "breath" then -- 0 -> 1 over 45 % (in), back over 55 % (out)
		if u < 0.45 then
			return 0.5 - 0.5 * math.cos(math.pi * u / 0.45)
		end
		return 0.5 + 0.5 * math.cos(math.pi * (u - 0.45) / 0.55)
	elseif shape == "lift" then
		return 0.5 - 0.5 * math.cos(2 * math.pi * u)
	end
	return math.sin(2 * math.pi * u)
end

-- CFrame helpers matching the Python 4x4 maths (Roblox studs, +Y up, +Z front, +X left)
function Maths.about(p: Vector3, r: CFrame): CFrame
	return CFrame.new(p) * r * CFrame.new(-p)
end

return Maths
