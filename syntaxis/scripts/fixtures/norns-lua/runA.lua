-- Probabilistic Arpeggiator
-- A 16-step arpeggiator with cutoff and release controls

engine.name = 'PolyPerc'

local scale = MusicUtil.generate_scale(40, "chromatic", 12)  -- Root note 40 (C2), chromatic scale, 12 notes
local steps = {}
local pos = 1
local playing = false
local step_duration = 1/4  -- Quarter note duration

-- Initialize the step probabilities to 50%
for i=1, 16 do
  steps[i] = {note = math.random(1, #scale), probability = 0.5}
end

function init()
  params:add_group("Arpeggiator", 4)

  -- Steps group
  for i=1, 16 do
    local id = "step" .. i
    local name = "Step " .. i
    params:add{type = "control", id = id, name = name,
      controlspec = controlspec.new(0, 1, 'lin', 0.01, steps[i].probability, 'prob'),
      action = function(x) steps[i].probability = x end}
  end

  -- Cutoff parameter
  params:add{type = "control", id = "cutoff", name = "Cutoff",
    controlspec = controlspec.new(50, 5000, 'exp', 0, 800, 'hz'),
    action = function(x) engine.cutoff(x) end}

  -- Release parameter
  params:add{type = "control", id = "release", name = "Release",
    controlspec = controlspec.new(0.1, 5, 'exp', 0.01, 1, 's'),
    action = function(x) engine.release(x) end}

  -- Start/Stop transport callbacks
  clock.run(function()
    while true do
      clock.sync(step_duration)
      if playing then trigger_step() end
    end
  end)

  params:default()
  redraw()
end

function trigger_step()
  local step = steps[pos]
  if math.random() < step.probability then
    local note = scale[step.note]
    engine.hz(MusicUtil.note_num_to_freq(note))
  end
  pos = pos % 16 + 1
  redraw()
end

function enc(n, delta)
  if n == 2 then
    params:delta("cutoff", delta)
  elseif n == 3 then
    params:delta("release", delta)
  else
    params:delta("step" .. pos, delta / 10.0)  -- Adjust the current step probability
  end
end

function key(n, z)
  if n == 2 and z == 1 then
    playing = not playing
    redraw()
  elseif n == 3 and z == 1 then
    pos = (pos - 1) % 16 + 1  -- Cycle through steps with K2 press
  end
end

function redraw()
  screen.clear()

  -- Draw step probabilities
  for i=1, 16 do
    local y = i * 3.5
    local prob = params:get("step" .. i)
    screen.level(i == pos and 15 or (prob > 0 and 4 or 1))
    screen.move(0, y)
    screen.text("Step " .. i .. ": " .. string.format("%.2f", prob))

    -- Draw probability bar
    local bar_width = math.floor(prob * 30)  -- Scale to fit on the screen
    screen.level(4)
    screen.rect(64, y - 1.5, bar_width, 2)
    screen.fill()
  end

  -- Draw cutoff and release values
  screen.move(0, 64)
  screen.level(15)
  screen.text("Cutoff: " .. params:string("cutoff"))
  screen.move(0, 60)
  screen.text("Release: " .. params:string("release"))

  screen.update()
end

function cleanup()
  -- Stop any playing notes
  engine.hz(0)
end
