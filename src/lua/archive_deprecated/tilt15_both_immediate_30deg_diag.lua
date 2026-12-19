-- AI-assisted: fixed 15-degree Hexa X, derived from normal_hexa_x.lua.
-- Stock ArduCopter 4.7.0. Read EXPLANATION_ja.md before installation.
-- LEVEL routes roll/pitch to direct XY; LEAN retains conventional lean commands.
-- Fixed tilt only: no servo motion, arming, takeoff or landing commands.
assert(not arming:is_armed(), "Tilt15: initialize only while disarmed")
assert(param:get("FRAME_CLASS") == 16, "Tilt15 requires FRAME_CLASS=16")
assert(param:get("FRAME_TYPE") == 1, "Tilt15 requires FRAME_TYPE=1")

assert(param:get("FSTRATE_ENABLE") == 0, "Tilt15 switch requires FSTRATE_ENABLE=0")

local motor_count = {0, 0, 0, 0, 0, 0}
for channel = 1, 32 do
    local fn = param:get("SERVO" .. channel .. "_FUNCTION")
    if fn and fn >= 33 and fn <= 38 then
        motor_count[fn - 32] = motor_count[fn - 32] + 1
    end
end
for motor = 1, 6 do
    assert(motor_count[motor] == 1,
           "Tilt15 requires exactly one output for Motor" .. motor)
end

-- Copter 4.7.0 uses degrees for ATC_ANGLE_MAX.
-- Keep horizontal requests bounded; this does not bound every combined wrench.
assert(param:get("ATC_ANGLE_MAX") == 30,
       "Tilt15 direct XY requires ATC_ANGLE_MAX=30")
local loit_angle = param:get("LOIT_ANG_MAX")
assert(loit_angle and loit_angle > 0 and loit_angle <= 30,
       "Tilt15 direct XY requires LOIT_ANG_MAX in (0,30]")

local sqrt3 = math.sqrt(3)
local tilt = math.rad(15)
-- Half of the ideal force-inverse XY gain, reserving thrust margin.
local xy_gain = math.cos(tilt) / math.sin(tilt)

-- Normal Hexa X angle/yaw/test order, plus forward/right axis directions.
-- Motor1 right middle, 2 left middle, 3 front left, 4 rear right,
-- Motor5 front right, 6 rear left. Front is aircraft +X, right is +Y.
-- M1/M2: front; M3/M4: rear-left; M5/M6: rear-right.
local definition = {
    {90,   -1, 2,  1,   0},
    {-90,   1, 5,  1,   0},
    {-30,  -1, 6, -0.5, -sqrt3 / 2},
    {150,   1, 3, -0.5, -sqrt3 / 2},
    {30,    1, 1, -0.5,  sqrt3 / 2},
    {-150, -1, 4, -0.5,  sqrt3 / 2},
}
for i, def in ipairs(definition) do
    -- 6DoF does NOT normalize RPY at init.
    -- Match the normal Hexa X's normalized per-axis coefficients explicitly.
    Motors_6DoF:add_motor(i - 1,
        0.5 * math.cos(math.rad(def[1] + 90)),
        math.cos(math.rad(def[1])) / sqrt3,
        0.5 * def[2],
        1,
        xy_gain * def[4],
        xy_gain * def[5],
        false,
        def[3])
end
assert(Motors_6DoF:init(6), "Tilt15: motor init failed")

-- Only the behaviour changes. FRAME_CLASS and the motor matrix never change.
-- AI-assisted research candidate; verified against ArduCopter commit 1511f271.
-- RC option 300: LOW=conventional lean, HIGH=level/direct-XY, MIDDLE=hold.
-- The official example reads the switch only on the arm/E-stop edge;
-- this version polls it throughout operation.
local option_count = 0
for channel = 1, 16 do
    if param:get("RC" .. channel .. "_OPTION") == 300 then
        option_count = option_count + 1
    end
end
assert(option_count == 1, "Tilt15 switch: assign option 300 exactly once")
local sw = rc:find_channel_for_option(300)
assert(sw, "Tilt15 switch: missing RC option 300")
local roll_ch = rc:get_channel(param:get("RCMAP_ROLL"))
local pitch_ch = rc:get_channel(param:get("RCMAP_PITCH"))
local yaw_ch = rc:get_channel(param:get("RCMAP_YAW"))
assert(roll_ch and pitch_ch and yaw_ch, "Tilt15 switch: invalid RC mapping")

-- For this upright aircraft, retain a level reference. Do not capture an
-- arbitrary tilted/upside-down arming attitude as the official demo does.
attitude_control:set_offset_roll_pitch(0, 0)
attitude_control:set_forward_enable(false)
attitude_control:set_lateral_enable(false)
local active = 0
motors:set_frame_string("Lua Tilt15 both ASAP")
gcs:send_text(6, "Tilt15 switch Ready; BOTH ASAP LOW=LEAN HIGH=LEVEL")

-- DIAG HELPER BEGIN: observation only; no control writes.
local diag_sw_channel = 0
for channel = 1, 16 do
    if param:get("RC" .. channel .. "_OPTION") == 300 then
        diag_sw_channel = channel
    end
end
local diag_seq = 0
local diag_errors = 0
local function write_diagnostics(valid, request)
    diag_seq = (diag_seq + 1) % 65536
    local ok = pcall(function()
        logger:write("T15D",
            "S,Q,V,PWM,RIn,PIn,YIn,Roll,Pitch,Yaw,Arm,Err,Seq",
            "BBBHffffffBBH",
            active, request + 1, valid and 1 or 0,
            rc:get_pwm(diag_sw_channel) or 0,
            roll_ch:norm_input_dz(), pitch_ch:norm_input_dz(), yaw_ch:norm_input_dz(),
            math.deg(ahrs:get_roll_rad()), math.deg(ahrs:get_pitch_rad()),
            math.deg(ahrs:get_yaw_rad()), arming:is_armed() and 1 or 0,
            diag_errors, diag_seq)
    end)
    if not ok then
        -- Counts Lua exceptions only, not all possible logger buffer drops.
        diag_errors = math.min(diag_errors + 1, 255)
    end
end
-- DIAG HELPER END

-- Apply either valid end-position on the first poll.
-- No debounce, stick-centering or attitude-entry gate in either direction.
local function update()
    local valid = rc:has_valid_input()
    local request = -1
    if valid then
        local pos = sw:get_aux_switch_pos()
        if pos == 0 then
            request = 0
        elseif pos == 2 then
            request = 1
        end
    end
    if valid and request >= 0 and request ~= active then
        local direct = request == 1
        attitude_control:set_forward_enable(direct)
        attitude_control:set_lateral_enable(direct)
        active = request
        gcs:send_text(6, direct and "Tilt15: LEVEL direct XY"
            or "Tilt15: LEAN conventional control")
    end
    -- Global invalid RC or middle holds the current behaviour.
    -- This API may return LOW on an individual switch read failure.
    -- Existing RC failsafe and E-stop remain managed by ArduCopter.
    logger:write("T15S", "State,Request,RCValid,Pending", "BBBB",
        active, request + 1, valid and 1 or 0, 0)
    -- DIAG CALL BEGIN
    write_diagnostics(valid, request)
    -- DIAG CALL END
    return update, 100
end
return update()
