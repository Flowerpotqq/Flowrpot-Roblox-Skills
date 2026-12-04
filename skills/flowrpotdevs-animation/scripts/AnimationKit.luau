--!strict
--[[
	AnimationKit: track lifecycle for a part-built rig (AnimationController + Animator), marker hooks,
	cleanup on removal, and tweens for properties that are NOT joints.

	Status: NOT RUN IN STUDIO. Written from the rules in references/roblox.md; adapt and test before
	production.

	Part of flowrpotdevs-animation. MIT License, Copyright (c) 2026 Flowerpotqq (see LICENSE).
	Adapted from AnimationLoader.lua and TweenHelper.lua in nonlooped/roblox-suite
	(github.com/nonlooped/roblox-suite, commit c714ea4), MIT License, Copyright (c) 2026 nonlooped,
	with track-lifecycle and tween-ownership rules from TabooHarmony/roblox-brain
	(github.com/TabooHarmony/roblox-brain, commit 52f03ef), MIT License, Copyright (c) 2026 TabooHarmony.
	Full notices: THIRD-PARTY-NOTICES.md.

	Changes from the originals: tracks are named and loaded once each; cleanup runs on Ended, not
	Stopped; Stop never uses a zero fade; marker handlers are deferred; everything is disconnected
	when the rig leaves the game; tweens refuse Motor6D and Bone targets; sequences only advance on
	a Completed (not Cancelled) state and can be cancelled as a whole.

	Use (client, one kit per creature):
		local kit = AnimationKit.new(animator, model)
		kit:Preload({ breathAnim, roarAnim })
		kit:Load("Breath", breathAnim, Enum.AnimationPriority.Idle, true)
		kit:Load("Roar", roarAnim, Enum.AnimationPriority.Action3, false)
		kit:OnMarker("Roar", "JawOpenMax", function(param) Effects.breathCone(model, param) end)
		kit:Play("Breath")
		kit:Play("Roar", 0.15)
]]

local ContentProvider = game:GetService("ContentProvider")
local TweenService = game:GetService("TweenService")

local MIN_FADE = 1 / 30 -- Stop(0) can freeze Motor6Ds
local MUTE_WEIGHT = 0.0001 -- AdjustWeight(0) misbehaves; mute with a tiny weight

local AnimationKit = {}
AnimationKit.__index = AnimationKit

type Entry = {
	animation: Animation,
	track: AnimationTrack,
	connections: { RBXScriptConnection },
}

export type Kit = typeof(setmetatable(
	{} :: {
		animator: Animator?,
		entries: { [string]: Entry },
		connections: { RBXScriptConnection },
		tweens: { [Tween]: boolean },
		destroyed: boolean,
	},
	AnimationKit
))

function AnimationKit.new(animator: Animator, owner: Instance?): Kit
	assert(animator and animator:IsA("Animator"), "AnimationKit needs an Animator")
	local self = setmetatable({
		animator = animator,
		entries = {},
		connections = {},
		tweens = {},
		destroyed = false,
	}, AnimationKit)
	-- Clean up when the rig leaves the game.
	local root: Instance = owner or animator
	table.insert(
		self.connections,
		root.AncestryChanged:Connect(function(_, parent)
			if parent == nil then
				self:Destroy()
			end
		end)
	)
	return self
end

-- Preload Animation instances (never tracks). Yields. Only for the state about to play.
function AnimationKit:Preload(animations: { Animation })
	local ok, err = pcall(function()
		ContentProvider:PreloadAsync(animations)
	end)
	if not ok then
		warn("AnimationKit: preload failed, playing anyway:", err)
	end
end

-- Load once per Animator per clip and keep the track. Returns the cached track on a repeat call.
function AnimationKit:Load(name: string, animation: Animation, priority: Enum.AnimationPriority, looped: boolean?): AnimationTrack
	assert(not self.destroyed, "AnimationKit destroyed")
	local existing = self.entries[name]
	if existing then
		return existing.track
	end
	local animator = assert(self.animator, "no Animator")
	local track = animator:LoadAnimation(animation)
	track.Priority = priority
	if looped ~= nil then
		track.Looped = looped
	end
	self.entries[name] = { animation = animation, track = track, connections = {} }
	return track
end

function AnimationKit:Track(name: string): AnimationTrack?
	local entry = self.entries[name]
	return if entry then entry.track else nil
end

-- Wait (bounded) until a freshly registered or loaded clip reports a length.
function AnimationKit:WaitForLength(name: string, timeout: number?): boolean
	local entry = self.entries[name]
	if not entry then
		return false
	end
	local deadline = os.clock() + (timeout or 2)
	while entry.track.Length <= 0 and os.clock() < deadline do
		task.wait()
	end
	return entry.track.Length > 0
end

function AnimationKit:Play(name: string, fade: number?, weight: number?, speed: number?): AnimationTrack?
	local entry = self.entries[name]
	if not entry or self.destroyed then
		warn("AnimationKit: no track named", name)
		return nil
	end
	entry.track:Play(math.max(fade or 0.1, MIN_FADE), weight or 1, speed or 1)
	return entry.track
end

function AnimationKit:Stop(name: string, fade: number?)
	local entry = self.entries[name]
	if entry and entry.track.IsPlaying then
		entry.track:Stop(math.max(fade or 0.1, MIN_FADE))
	end
end

function AnimationKit:Mute(name: string, fade: number?)
	local entry = self.entries[name]
	if entry and entry.track.IsPlaying then
		entry.track:AdjustWeight(MUTE_WEIGHT, fade or 0.1)
	end
end

-- Effects and sounds from a marker. The handler gets the marker's parameter string and runs deferred.
-- Never decide damage here: the server checks hits itself.
function AnimationKit:OnMarker(name: string, marker: string, handler: (string) -> ()): RBXScriptConnection?
	local entry = self.entries[name]
	if not entry then
		return nil
	end
	local conn = entry.track:GetMarkerReachedSignal(marker):Connect(function(param: string)
		task.defer(handler, param)
	end)
	table.insert(entry.connections, conn)
	return conn
end

-- Stopped: the fade has begun (natural end or an explicit Stop). Chain the next move here.
function AnimationKit:OnStopped(name: string, handler: () -> ()): RBXScriptConnection?
	local entry = self.entries[name]
	if not entry then
		return nil
	end
	local conn = entry.track.Stopped:Connect(handler)
	table.insert(entry.connections, conn)
	return conn
end

-- Ended: the track no longer touches the pose. Clean up effects here.
function AnimationKit:OnEnded(name: string, handler: () -> ()): RBXScriptConnection?
	local entry = self.entries[name]
	if not entry then
		return nil
	end
	local conn = entry.track.Ended:Connect(handler)
	table.insert(entry.connections, conn)
	return conn
end

-- Server Authority: tracks can be replaced by a rollback, so look the track up by id each tick.
function AnimationKit.findPlaying(animator: Animator, animationId: string): AnimationTrack?
	for _, track in animator:GetPlayingAnimationTracks() do
		if track.Animation and track.Animation.AnimationId == animationId then
			return track
		end
	end
	return nil
end

function AnimationKit:StopAll(fade: number?)
	for _, entry in self.entries do
		if entry.track.IsPlaying then
			entry.track:Stop(math.max(fade or 0.1, MIN_FADE))
		end
	end
end

---------------------------------------------------------------------------------------------------
-- Tweens: only for what is not a joint (root position, model pivot or scale, lights, UI).
---------------------------------------------------------------------------------------------------

local function assertNotJoint(instance: Instance)
	assert(
		not (instance:IsA("Motor6D") or instance:IsA("Bone") or instance:IsA("AnimationConstraint")),
		"AnimationKit: never tween a joint; the Animator owns C0, C1 and Transform"
	)
end

function AnimationKit.info(duration: number, style: Enum.EasingStyle?, direction: Enum.EasingDirection?, delay: number?): TweenInfo
	return TweenInfo.new(duration, style or Enum.EasingStyle.Quad, direction or Enum.EasingDirection.Out, 0, false, delay or 0)
end

-- Start a tween owned by this kit; it is cancelled when the kit is destroyed.
function AnimationKit:Tween(instance: Instance, info: TweenInfo, goal: { [string]: any }): Tween
	assertNotJoint(instance)
	local tween = TweenService:Create(instance, info, goal)
	self.tweens[tween] = true
	-- Forget it when done (fires on Completed and on Cancelled). Not destroyed here, so other
	-- Completed handlers (Sequence) still run; an unreferenced finished tween is collected.
	tween.Completed:Once(function()
		self.tweens[tween] = nil
	end)
	tween:Play()
	return tween
end

export type Step = { instance: Instance, info: TweenInfo, goal: { [string]: any } }

-- Play steps one after another. A step starts only when the previous one COMPLETED (not cancelled);
-- DelayTime is not a queue. Returns a function that cancels the rest of the sequence.
function AnimationKit:Sequence(steps: { Step }, onDone: (() -> ())?): () -> ()
	local cancelled = false
	local current: Tween? = nil
	local index = 0
	local function nextStep()
		if cancelled or self.destroyed then
			return
		end
		index += 1
		local step = steps[index]
		if not step then
			if onDone then
				onDone()
			end
			return
		end
		local tween = self:Tween(step.instance, step.info, step.goal)
		current = tween
		tween.Completed:Once(function(state: Enum.PlaybackState)
			if state == Enum.PlaybackState.Completed then
				nextStep()
			end
		end)
	end
	nextStep()
	return function()
		cancelled = true
		if current then
			current:Cancel()
		end
	end
end

function AnimationKit:Destroy()
	if self.destroyed then
		return
	end
	self.destroyed = true
	for tween in self.tweens do
		tween:Cancel()
	end
	table.clear(self.tweens)
	for _, entry in self.entries do
		if entry.track.IsPlaying then
			entry.track:Stop(0.1)
		end
		for _, conn in entry.connections do
			conn:Disconnect()
		end
		table.clear(entry.connections)
	end
	table.clear(self.entries)
	for _, conn in self.connections do
		conn:Disconnect()
	end
	table.clear(self.connections)
	self.animator = nil
end

return AnimationKit
