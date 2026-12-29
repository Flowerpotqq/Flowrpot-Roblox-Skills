-- LocalScript helper. Owns only a free wrapper's Position and Visible.
-- Pass absolute poses in the wrapper parent's space, not incremental offsets.
local GuiService = game:GetService("GuiService")
local TweenService = game:GetService("TweenService")

local Slide = {}

function Slide.bind(panel: GuiObject, shown: UDim2, hidden: UDim2, options)
    options = options or {}
    local wanted = panel.Visible
    local disposed = false
    local active, finished, preference, removing
    local generation = 0
    local controller = {}

    local function stop()
        generation += 1
        if finished then
            finished:Disconnect()
            finished = nil
        end
        if active then
            active:Cancel()
            active:Destroy()
            active = nil
        end
    end

    local function settle()
        stop()
        panel.Position = if wanted then shown else hidden
        panel.Visible = wanted
    end

    function controller:Set(open: boolean, instant: boolean?)
        if disposed then return end
        local changed = wanted ~= open
        wanted = open
        local seconds = if open then (options.enter or 0.28) else (options.exit or 0.18)
        if instant or GuiService.ReducedMotionEnabled or seconds <= 0 then
            settle()
            return
        end
        if not changed and active then return end
        stop() -- leaves Position at its actual interpolated value on reversal
        local goal = if open then shown else hidden
        if panel.Position == goal then
            panel.Visible = open
            return
        end
        local ticket = generation
        local direction = if open then Enum.EasingDirection.Out else Enum.EasingDirection.In
        local style = if open then Enum.EasingStyle.Cubic else Enum.EasingStyle.Quad
        local info = TweenInfo.new(seconds, options.style or style, options.direction or direction)
        local tween = TweenService:Create(panel, info, {Position = goal})
        active = tween
        finished = tween.Completed:Connect(function(state)
            if disposed or ticket ~= generation or active ~= tween then return end
            finished:Disconnect()
            active, finished = nil, nil
            tween:Destroy()
            if state == Enum.PlaybackState.Completed then
                panel.Visible = wanted
            end
        end)
        panel.Visible = true
        if not disposed and active == tween then tween:Play() end
    end

    function controller:Destroy()
        if disposed then return end
        disposed = true
        preference:Disconnect()
        removing:Disconnect()
        stop()
    end

    preference = GuiService:GetPropertyChangedSignal("ReducedMotionEnabled"):Connect(function()
        if not disposed and GuiService.ReducedMotionEnabled then settle() end
    end)
    removing = panel.Destroying:Connect(function() controller:Destroy() end)
    settle()
    return controller
end

return Slide
