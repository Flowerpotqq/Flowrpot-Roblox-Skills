-- Headless spec for AliveKit's BodyTrack (the pure part: new, sample, matrix). Run with Lune:
--     lune run scripts/AliveKit/spec/BodyTrack.spec.luau
-- The vectors come from make_bodytrack_vectors.py (the Python that wrote the track). Exits non-zero on a failure.

local BodyTrack = require("../BodyTrack")
local V = require("./BodyTrack.vectors")

local fails, passes = 0, 0
local function check(name: string, ok: boolean, info: string?)
	if ok then
		passes += 1
		print("PASS  " .. name .. (if info then "   " .. info else ""))
	else
		fails += 1
		print("FAIL  " .. name .. (if info then "   " .. info else ""))
	end
end

local function maxErr(a: { number }, b: { number }): number
	local e = 0
	for i = 1, 12 do
		e = math.max(e, math.abs(a[i] - b[i]))
	end
	return e
end

-- 1. matrix() against the Python, on a one-shot track and a loop
for name, set in V do
	local bt = BodyTrack.new(set.track)
	local worst, at = 0, 0
	for _, c in set.cases do
		local e = maxErr({ bt:matrix(c.t) }, c.m)
		if e > worst then
			worst, at = e, c.t
		end
	end
	check(
		`{name}: matrix matches make_action.py's body_matrix at {#set.cases} times`,
		worst < 1e-9,
		`max error {worst} at t {at}`
	)
end

local once = BodyTrack.new(V.once.track)
local f = V.once.track.frames

-- 2. sample() returns the frames at their own times, and the halfway value between two frames
local keyWorst = 0
for k, fr in f do
	local r, w, p, ro, y = once:sample((k - 1) / once.fps)
	keyWorst = math.max(
		keyWorst,
		math.abs(r - fr.rise),
		math.abs(w - fr.fwd),
		math.abs(p - fr.pitch),
		math.abs(ro - fr.roll),
		math.abs(y - fr.yaw)
	)
end
check("sample hits every frame at its time", keyWorst < 1e-9, `max error {keyWorst}`)
local k = math.floor(#f / 2)
local _, _, _, _, yMid = once:sample((k - 0.5) / once.fps)
check(
	"sample is linear between frames",
	math.abs(yMid - (f[k].yaw + f[k + 1].yaw) / 2) < 1e-9,
	`yaw {yMid}`
)

-- 3. held at the ends (a one-shot), wrapped (a loop)
local _, _, _, _, yEnd = once:sample(once.length + 5)
local _, _, _, _, yStart = once:sample(-5)
check(
	"a one-shot holds its last and first frames",
	yEnd == f[#f].yaw and yStart == f[1].yaw,
	`yaw {yStart} .. {yEnd}`
)
local lp = BodyTrack.new(V.loop.track)
local a = { lp:matrix(0.4) }
local b = { lp:matrix(0.4 + 3 * lp.length) }
check("a loop repeats every period", maxErr(a, b) < 1e-9, `period {lp.length} s`)

-- 4. the rotation part stays a rotation (orthonormal, det 1) through a full spin
local worstOrtho = 0
for i = 0, 60 do
	local m = { once:matrix(once.length * i / 60) }
	local r = { { m[4], m[5], m[6] }, { m[7], m[8], m[9] }, { m[10], m[11], m[12] } }
	for x = 1, 3 do
		for y = 1, 3 do
			local d = r[x][1] * r[y][1] + r[x][2] * r[y][2] + r[x][3] * r[y][3]
			worstOrtho = math.max(worstOrtho, math.abs(d - (if x == y then 1 else 0)))
		end
	end
	local det = r[1][1] * (r[2][2] * r[3][3] - r[2][3] * r[3][2])
		- r[1][2] * (r[2][1] * r[3][3] - r[2][3] * r[3][1])
		+ r[1][3] * (r[2][1] * r[3][2] - r[2][2] * r[3][1])
	worstOrtho = math.max(worstOrtho, math.abs(det - 1))
end
check("the rotation stays orthonormal with det 1", worstOrtho < 1e-9, `max error {worstOrtho}`)

-- 5. the pivot stays put under a pure turn: a 360 spin ends where it started
local m0, m1 = { once:matrix(0) }, { once:matrix(once.length) }
check("a full spin ends on its start", maxErr(m0, m1) < 1e-9, `yaw {f[1].yaw} -> {f[#f].yaw}`)

-- 6. bad tracks are refused
check("a track with no frames is refused", not pcall(BodyTrack.new, { frames = {} }))
check(
	"a frame missing a channel is refused",
	not pcall(
		BodyTrack.new,
		{ fps = 30, frames = { { t = 0, rise = 0, fwd = 0, pitch = 0, roll = 0 } } }
	)
)
check("frames not 1/fps apart are refused", not pcall(BodyTrack.new, {
	fps = 30,
	frames = {
		{ t = 0, rise = 0, fwd = 0, pitch = 0, roll = 0, yaw = 0 },
		{ t = 0.5, rise = 0, fwd = 0, pitch = 0, roll = 0, yaw = 0 },
	},
}))

print(`\n{passes}/{passes + fails} pass`)
if fails > 0 then
	error(`{fails} BodyTrack spec checks failed`)
end
