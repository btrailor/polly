-- {{PROJECT_NAME}}
-- {{PROJECT_NAME}} for monome norns
--
-- A norns Lua script generated from the Syntaxis norns-script scaffold.
-- The norns-lua pattern pack is pre-wired for this scaffold.

local MusicUtil = require 'musicutil'

-- Engine selection: set engine.name at file top level, never inside init().
-- Use ENGINE_NAME variable to control this at scaffold instantiation time.
{{ENGINE_LINE}}

-- Forward declarations for helpers (define above first use)
local update_params

-- Parameters
function init_params()
  params:add_group("{{PROJECT_NAME}}", 4)

  params:add_option("scale", "Scale", MusicUtil.SCALES, 1)
  params:add_number("root", "Root", 0, 11, 0)
  params:add_slider("density", "Density", 0, 100, 50)
  params:add_trigger("randomize", "Randomize")

  params:set_action("randomize", function()
    params:set("density", math.random(0, 100))
    update_params()
  end)

  params:bang()
end

-- State
local state = {
  notes = {},
  active = false,
}

-- Called when params change
function update_params()
  local scale_name = params:string("scale")
  local root = params:get("root")
  state.notes = MusicUtil.generate_scale_of_length(root, scale_name, 8)
  redraw()
end

-- Lifecycle: init runs once at script load
function init()
  init_params()
  state.active = true
  redraw()
end

-- Lifecycle: enc handler (n = 1..3 encoder, delta = signed rotation)
function enc(n, delta)
  if n == 1 then
    -- encoder 1: navigation / mode select
  elseif n == 2 then
    -- encoder 2: primary parameter
  elseif n == 3 then
    -- encoder 3: secondary parameter
  end
  redraw()
end

-- Lifecycle: key handler (n = 1..3 button, z = 1 press / 0 release)
function key(n, z)
  if n == 2 and z == 1 then
    -- button 2 press
  elseif n == 3 and z == 1 then
    -- button 3 press
  end
  redraw()
end

-- Lifecycle: redraw — screen is 128x64 px, levels 0-15
-- MUST start with screen.clear() and end with screen.update()
function redraw()
  screen.clear()
  screen.level(15)
  screen.move(0, 10)
  screen.text("{{PROJECT_NAME}}")
  screen.move(0, 30)
  screen.level(4)
  screen.text("density: " .. params:get("density"))
  screen.update()
end

-- Lifecycle: cleanup — runs on script close
-- norns auto-frees: engine, metros, clocks, grid/midi/arc connections
-- You must clean up: anything you required that holds state,
-- files you opened, notes sent to external MIDI gear (send note-offs).
function cleanup()
  state.active = false
end