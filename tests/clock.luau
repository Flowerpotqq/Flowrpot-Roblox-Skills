local Clock = require("../skills/flowrpotdevs-cinematics/scripts/RevealClock")
local plan = {seconds = 2, repeatSeconds = 1.5, beats = {{k = 0}, {k = .375}, {k = 1}}}
local function test(options, times, expected, status)
    local draws, cues, exits = {}, {}, {}
    local player = Clock(plan, options, function(k, reduced)
        assert(reduced == (options.reducedMotion or false))
        table.insert(draws, k)
    end, function(beat)
        table.insert(cues, beat.k)
    end, function(reason)
        table.insert(exits, reason)
    end)
    for _, t in times do player.update(t) end
    player.stop()
    player.update(20)
    assert(#exits == 1 and exits[1] == status)
    assert(#cues == expected)
    if status ~= "cancelled" then assert(draws[#draws] == 1) end
end
test({}, {0, .2, .75, .75, 2}, 3, "complete")
test({isRepeat = true}, {0, 1.5}, 3, "complete")
test({reducedMotion = true}, {0}, 0, "reduced")
test({}, {0, .6}, 1, "cancelled")
test({isRepeat = true}, {0, .5625}, 2, "cancelled")
local exits = 0
local player = Clock(plan, {}, function() error("fixture") end, function() end, function(reason)
    assert(reason == "error")
    exits += 1
end)
assert(not pcall(player.update, 0))
player.stop()
assert(exits == 1)
print("6 clock scenarios passed")
