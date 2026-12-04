--!strict
-- BodyTrack: an AliveKit add-on that plays a body track (the root's rise, fwd, pitch, roll and yaw per frame, as
-- make_action.py writes body_track.json) on a part-built model whose anchored body is moved by code. A baked
-- KeyframeSequence turns the Motor6Ds; it cannot move the anchored body, so the hop, the spin's turn, a crouch or a
-- rear-up lives here, played in step with the clip.
--
--     local BodyTrack = require(path.to.AliveKit.BodyTrack)
--     local data = require(path.to.BodyTrack_Spin)          -- body_track.json as a table (track_to_luau.py)
--     local anim = animator:LoadAnimation(animation)        -- the clip with the joints
--     anim:Play()
--     local play = BodyTrack.play(model, data, { syncTo = anim })
--     play.stop()                                           -- stops early; puts the body back where it started
--
-- Per frame: body = base * T(0, rise, fwd) * about(pivot, Ry(yaw) * Rx(-pitch) * Rz(roll)), base = the model's pivot
-- turned to face the file's +Z (AliveKit's FLIP), degrees and studs, the pivot in the model's file coordinates.
--
-- While a baked clip plays on a model the kit also drives, unregister the kit's handle first and register it again
-- after: the kit writes Motor6D.Transform in PreSimulation, after the Animator, so it would win.
--
-- Tested headless in Lune: sample() and matrix() against the Python that wrote the track (spec/BodyTrack.spec.luau).
-- NOT RUN in Roblox: play() and cframe() have not been tried in Studio or on a phone.

export type Frame =
	{ t: number, rise: number, fwd: number, pitch: number, roll: number, yaw: number }
export type Track = { fps: number?, pivot: { number }?, loop: boolean?, frames: { Frame } }

local FLIP_Y = math.pi -- the pivot looks along the file's +Z; CFrame LookVector is -Z

local BodyTrack = {}
BodyTrack.__index = BodyTrack

export type BodyTrack = typeof(setmetatable(
	{} :: {
		frames: { Frame },
		n: number,
		fps: number,
		loop: boolean,
		length: number,
		px: number,
		py: number,
		pz: number,
	},
	BodyTrack
))

local CHANNELS = { "rise", "fwd", "pitch", "roll", "yaw" }

function BodyTrack.new(track: Track): BodyTrack
	assert(
		type(track) == "table" and type(track.frames) == "table",
		"BodyTrack: a track is a table with frames"
	)
	local frames = track.frames
	local n = #frames
	assert(n >= 1, "BodyTrack: a track needs at least one frame")
	local fps = track.fps or 30
	assert(type(fps) == "number" and fps > 0, "BodyTrack: fps must be above 0")
	for k, f in frames do
		for _, c in CHANNELS do
			assert(type((f :: any)[c]) == "number", `BodyTrack: frame {k} has no number for {c}`)
		end
		assert(
			math.abs(f.t - (k - 1) / fps) < 1e-3,
			`BodyTrack: frame {k} is not at {(k - 1) / fps} s (frames are 1/fps apart)`
		)
	end
	local p = track.pivot or { 0, 0, 0 }
	local self = setmetatable({
		frames = frames,
		n = n,
		fps = fps,
		loop = track.loop == true,
		length = (n - 1) / fps, -- a loop's last frame is a copy of its first, so this is also its period
		px = p[1] or 0,
		py = p[2] or 0,
		pz = p[3] or 0,
	}, BodyTrack)
	return self
end

-- The body's channels at time t (seconds): linear between frames, held at the ends, wrapped for a loop.
function BodyTrack.sample(self: BodyTrack, t: number): (number, number, number, number, number)
	local f = self.frames
	if self.n == 1 or self.length <= 0 then
		local a = f[1]
		return a.rise, a.fwd, a.pitch, a.roll, a.yaw
	end
	if self.loop then
		t = t % self.length
	else
		t = math.clamp(t, 0, self.length)
	end
	local x = t * self.fps
	local i = math.min(math.floor(x), self.n - 2) -- 0-based index of the frame before
	local w = x - i
	local a, b = f[i + 1], f[i + 2]
	return a.rise + (b.rise - a.rise) * w,
		a.fwd + (b.fwd - a.fwd) * w,
		a.pitch + (b.pitch - a.pitch) * w,
		a.roll + (b.roll - a.roll) * w,
		a.yaw + (b.yaw - a.yaw) * w
end

-- The body's offset from base at time t as CFrame.new's twelve numbers: x, y, z, then the rotation row by row.
-- R = Ry(yaw) * Rx(-pitch) * Rz(roll); position = pivot - R * pivot + (0, rise, fwd).
function BodyTrack.matrix(
	self: BodyTrack,
	t: number
): (
	number,
	number,
	number,
	number,
	number,
	number,
	number,
	number,
	number,
	number,
	number,
	number
)
	local rise, fwd, pitch, roll, yaw = self:sample(t)
	local cy, sy = math.cos(math.rad(yaw)), math.sin(math.rad(yaw))
	local cx, sx = math.cos(math.rad(-pitch)), math.sin(math.rad(-pitch))
	local cz, sz = math.cos(math.rad(roll)), math.sin(math.rad(roll))
	-- Ry * Rx
	local a00, a01, a02 = cy, sy * sx, sy * cx
	local a10, a11, a12 = 0, cx, -sx
	local a20, a21, a22 = -sy, cy * sx, cy * cx
	-- (Ry * Rx) * Rz
	local r00, r01, r02 = a00 * cz + a01 * sz, -a00 * sz + a01 * cz, a02
	local r10, r11, r12 = a10 * cz + a11 * sz, -a10 * sz + a11 * cz, a12
	local r20, r21, r22 = a20 * cz + a21 * sz, -a20 * sz + a21 * cz, a22
	local px, py, pz = self.px, self.py, self.pz
	local x = px - (r00 * px + r01 * py + r02 * pz)
	local y = py - (r10 * px + r11 * py + r12 * pz) + rise
	local z = pz - (r20 * px + r21 * py + r22 * pz) + fwd
	return x, y, z, r00, r01, r02, r10, r11, r12, r20, r21, r22
end

-- Roblox only: the offset as a CFrame.
function BodyTrack.cframe(self: BodyTrack, t: number): CFrame
	return CFrame.new(self:matrix(t))
end

export type Playing = { stop: (toStart: boolean?) -> (), track: BodyTrack }

-- Roblox only: play a track on a model with an anchored PrimaryPart. opts.syncTo = an AnimationTrack to follow
-- (its TimePosition drives the body, so speed, pauses and the clip's own length all match); else it plays at
-- opts.speed (default 1). opts.base overrides the model's pivot. opts.onDone runs once a non-looped track ends;
-- the last frame is held (a clip that ends at rest leaves the body where it started).
function BodyTrack.play(
	model: Model,
	track: Track | BodyTrack,
	opts: {
		syncTo: AnimationTrack?,
		speed: number?,
		base: CFrame?,
		onDone: (() -> ())?,
	}?
): Playing
	local o = opts or {}
	local bt: BodyTrack = if getmetatable(track :: any) == BodyTrack
		then track :: BodyTrack
		else BodyTrack.new(track :: Track)
	local root = model.PrimaryPart
	assert(root and root.Anchored, "BodyTrack: the model needs an anchored PrimaryPart (the body)")
	local base = o.base or (model:GetPivot() * CFrame.Angles(0, FLIP_Y, 0))
	local rootRel = base:Inverse() * root.CFrame
	local RunService = game:GetService("RunService")
	local t, started, conn = 0, false, nil :: RBXScriptConnection?

	local function stop(toStart: boolean?)
		if conn then
			conn:Disconnect()
			conn = nil
		end
		if toStart ~= false then
			root.CFrame = base * rootRel
		end
	end

	conn = RunService.PreSimulation:Connect(function(dt: number)
		local sync = o.syncTo
		local finished
		if sync then
			if sync.IsPlaying then
				started = true
				t = sync.TimePosition
			end
			finished = started and not sync.IsPlaying -- a fresh clip reports Length 0 for a few ms: wait for it to play
		else
			t += dt * (o.speed or 1)
			finished = not bt.loop and t >= bt.length
		end
		if finished and not bt.loop then
			t = bt.length
		end
		root.CFrame = base * bt:cframe(t) * rootRel
		if finished then
			stop(false)
			if o.onDone then
				task.spawn(o.onDone)
			end
		end
	end)
	return { stop = stop, track = bt }
end

return BodyTrack
