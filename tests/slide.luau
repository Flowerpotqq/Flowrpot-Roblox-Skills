-- Run with lune run tests/slide.luau from the repository root.
-- Host-independent lifecycle test. Simulated signals, no Studio or rendering.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local UDim2, Enum = roblox.UDim2, roblox.Enum

local function signal()
    local sig = {}
    function sig:Connect(callback)
        sig.callback = callback
        return {Disconnect = function() sig.callback = nil end}
    end
    function sig:fire(...)
        if self.callback then self.callback(...) end
    end
    return sig
end

local reduced = signal()
local settings = {ReducedMotionEnabled = false, GetPropertyChangedSignal = function(_,key)
    assert(key == "ReducedMotionEnabled")
    return reduced
end}
local made = {}
local services = {GuiService=settings, TweenService={}}
function services.TweenService:Create(node, info, target)
    local t = {Completed = signal(),duration=info.duration}
    table.insert(made, t)
    function t:Play() self.start = node.Position end
    function t:Cancel()
        self.cancelled = true
        self.Completed:fire(Enum.PlaybackState.Cancelled)
    end
    function t:endAtGoal()
        node.Position = target.Position
        self.Completed:fire(Enum.PlaybackState.Completed)
    end
    function t:Destroy() self.dead = true end
    return t
end
local Slide = luau.load(fs.readFile("skills/flowrpotdevs-ui/assets/Slide.luau"),{
    environment={game={GetService=function(_,key) return services[key] end}, Enum=Enum,
        TweenInfo={new=function(duration) return {duration=duration} end}},
})()
local panel = {Visible=false,Destroying=signal()}
local shown, hidden = UDim2.fromScale(.5,.5), UDim2.fromScale(.5,1.5)
local controller = Slide.bind(panel, shown, hidden)
assert(panel.Position==hidden and not panel.Visible)
controller:Set(true)
controller:Set(true)
assert(panel.Visible and #made==1 and made[1].start==hidden)
made[1]:endAtGoal()
assert(panel.Position==shown and made[1].dead)
controller:Set(false)
local late=made[2].Completed.callback
panel.Position=UDim2.fromScale(.5,.7)
controller:Set(true)
assert(made[2].cancelled and made[3].start==panel.Position)
late(Enum.PlaybackState.Completed)
assert(panel.Visible and not made[3].dead)
made[3]:endAtGoal()
controller:Set(false)
made[4]:endAtGoal()
assert(not panel.Visible and panel.Position==hidden)
controller:Set(true)
settings.ReducedMotionEnabled=true
reduced:fire()
assert(made[5].cancelled and panel.Position==shown and panel.Visible)
controller:Set(false)
assert(#made==5 and not panel.Visible and panel.Position==hidden)
settings.ReducedMotionEnabled=false
controller:Set(true,true)
assert(#made==5 and panel.Visible)
controller:Set(false)
panel.Destroying:fire()
controller:Destroy()
controller:Set(true)
assert(#made==6 and made[6].cancelled and not reduced.callback and not panel.Destroying.callback)
print("PASS slide poses, repeated input, reversal, stale completion, reduced motion, cleanup")
