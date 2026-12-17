-- One instance per presentation. Owner supplies elapsed seconds and non-yielding callbacks.
-- beats come from timeline.py. Never run rewards from a presentation callback.
return function(plan, options, draw, cue, cleanup)
    local duration = if options.isRepeat then plan.repeatSeconds or plan.seconds else plan.seconds
    assert(duration > 0 and duration < math.huge)
    local closed, nextBeat, last = false, 1, 0

    local function finish(reason)
        if closed then return end
        closed = true
        cleanup(reason)
    end

    local function update(seconds)
        if closed then return end
        local ok, problem = pcall(function()
            if options.reducedMotion then
                draw(1, true)
                finish("reduced")
                return
            end
            assert(seconds >= last and seconds < math.huge, "Expected monotonic elapsed seconds")
            last = seconds
            local k = math.min(seconds / duration, 1)
            draw(k, false)
            while not closed and plan.beats[nextBeat] and plan.beats[nextBeat].k <= k do
                local beat = plan.beats[nextBeat]
                nextBeat += 1
                cue(beat)
            end
            if k == 1 then finish("complete") end
        end)
        if not ok then
            finish("error")
            error(problem, 0)
        end
    end

    return {update = update, stop = function() finish("cancelled") end}
end
