-- Probabilistic Arpeggiator with Cutoff and Release Parameters

engine.name = "PolyPerc" -- Use PolyPerc or any other suitable engine

local steps = 16
local sequence = {}
local probabilities = {}

local cutoff = controlspec.new(20, 5000, 'exp', 0.1, 3000, 'Hz')
local release = controlspec.new(0.01, 4, 'exp', 0.01, 0.5, 's')

params:add_separator("Probabilistic Arpeggiator")
params:add_control("cutoff", "Cutoff Frequency", cutoff)
params:add_control("release", "Release Time", release)

-- Initialize the sequence with random notes and probabilities
for i = 1, steps do
    sequence[i] = math.random(30, 84) -- MIDI note numbers between C2 and C7
    probabilities[i] = math.random() * 1.0 -- Random probability from 0 to 1
end

local step_index = 1
local playing = false

-- Function to play the current note
function play_note()
    if playing then
        local prob = probabilities[step_index]
        if math.random() < prob then
            engine.hz(midi_to_hz(sequence[step_index]))
            engine.release(params:get("release"))
        end
        
        -- Update step index and wrap around
        step_index = (step_index % steps) + 1
        
        clock.sync(1/4) -- Sync to quarter note
        play_note()
    end
end

-- Function to convert MIDI note number to frequency in Hz
function midi_to_hz(note)
    return 440 * math.pow(2, (note - 69) / 12.0)
end

-- Start/stop the arpeggiator on key press
function enc(n, delta)
    if n == 3 then -- Use encoder 3 to start/stop
        playing = not playing
        if playing then
            play_note()
        end
    elseif n == 2 then -- Use encoder 2 to adjust cutoff frequency
        params:delta("cutoff", delta)
        engine.cutoff(params:get("cutoff"))
    elseif n == 1 then -- Use encoder 1 to adjust release time
        params:delta("release", delta)
    end
end

-- Function to update the screen with current step and note
function redraw()
    screen.clear()
    screen.level(15)

    for i = 1, steps do
        local x = (i - 1) * 6 + 20
        if i == step_index then
            screen.rect(x, 30, 4, 10)
            screen.fill()
        end
        screen.move(x, 50)
        screen.text(sequence[i])
    end

    screen.update()
end

-- Update the engine parameters when they change
params:bang()

redraw_clock = clock.run(function ()
    while true do
        redraw()
        clock.sleep(1/30) -- Refresh rate of 30 FPS
    end
end)
