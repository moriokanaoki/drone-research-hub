-- ISSUE-001 AIR-ONLY CAND5（純正ArduCopter 4.7.2 fb773567向け隔離検証候補・実機未承認）。旧版や他のミキサーと併用しない。
-- 固定傾斜15度六発機、ArduCopter 4.7.2 fb773567、可逆AM32・空中試験専用（WATER出力無効）。
-- RC9 は LEAN / LEVEL 即時選択。RC10 は <=1700=STOP（LOW/MIDとも停止）、>1700=AIR。
-- MAIN1..6 は Script1..6、SERVO9..14 は仮想 Motor1..6。
-- STAGE0 は中立、1 は単発ベンチ、2 は確認済み構成用。
-- 出力許可にはアーム・インターロック有効化後の STOP（0.5s・低スロットル）再確認が必要。

-- 1. Firmware / arming checks
assert(FWVersion:major() == 4 and FWVersion:minor() == 7 and FWVersion:patch() == 2, 'AW requires ArduCopter 4.7.2')
assert(string.sub(FWVersion:hash(), 1, 8) == 'fb773567', 'AW requires audited fb773567 firmware')
assert(not arming:is_armed(), "Tilt15: initialize only while disarmed")
local auth_id = assert(arming:get_aux_auth_id(), 'AW no auxiliary arming-check slot')
arming:set_aux_auth_failed(auth_id, 'AW: initialization pending')
assert(param:get("FRAME_CLASS") == 16, "Tilt15 requires FRAME_CLASS=16")
assert(param:get("FRAME_TYPE") == 1, "Tilt15 requires FRAME_TYPE=1")
assert(param:get("FSTRATE_ENABLE") == 0, "Tilt15 switch requires FSTRATE_ENABLE=0")

-- 2. Routing / angle limits
assert(param:get("ATC_ANGLE_MAX") == 30, "Tilt15 direct XY requires ATC_ANGLE_MAX=30")
local loiter_limit = param:get("LOIT_ANG_MAX")
assert(loiter_limit and loiter_limit > 0 and loiter_limit <= 30,
  "Tilt15 direct XY requires LOIT_ANG_MAX in (0,30]")

-- 3. AIR settings and fixed motor layout
local sqrt3 = math.sqrt(3)
local tilt_rad = math.rad(15)
local AIR_XY_GAIN = 4.2
local AIR_ATT_GAIN = 0.6
local AIR_ATT_GAIN_HIGH = 1.2
local ATT_GAIN_SLEW_RATE = .05
local HANDOFF_RATE = 20
local XY_TIME_CONSTANT, XY_SLEW_RATE = 0.1, 1.8
local THRUST_RESERVE = .03
local OBSERVER_UP, OBSERVER_XY = .6, .75
local AIR_DELAY_WARN_S = .025
local COMMIT_MAX_AGE_MS = 15
local layout = {
  {90, -1, 2, 1, 0},
  {-90, 1, 5, 1, 0},
  {-30, -1, 6, -0.5, -sqrt3 / 2},
  {150, 1, 3, -0.5, -sqrt3 / 2},
  {30, 1, 1, -0.5, sqrt3 / 2},
  {-150, -1, 4, -0.5, sqrt3 / 2},
}
-- モーター登録は初期化検査の後に行う。
-- BEGIN NUMERICAL CORE
local Control = (function()
  local Core = {}
  function Core.lean_gain(collective, band)
    local bounded = math.max(-1, math.min(1, collective / band))
    return bounded * (1.5 - .5 * bounded * bounded)
  end
  function Core.slew(previous, target, max_step)
    return previous + math.max(-max_step, math.min(max_step, target - previous))
  end
  function Core.clip(value, lo, hi) return math.max(lo, math.min(hi, value)) end
  function Core.finite(value)
    return type(value) == 'number' and value == value and math.abs(value) < math.huge
  end
  function Core.dead(value, deadband)
    if math.abs(value) <= deadband then return 0 end
    return (value > 0 and 1 or -1) * (math.abs(value) - deadband) / (1 - deadband)
  end
  function Core.throttle(pwm, rc_min, rc_max, reversed)
    local throttle = Core.clip((pwm - rc_min) / (rc_max - rc_min), 0, 1)
    return reversed == 1 and 1 - throttle or throttle
  end
  -- AM32 PWM: db uses EEPROM units; output uses microseconds.
  function Core.pwm(drive, pwm_min, pwm_max, neutral, db)
    drive = Core.clip(drive, -1, 1)
    if math.abs(drive) < .000001 then return neutral end
    local am32_input, pwm_out
    if drive > 0 then
      am32_input = 1000 + 2 * db + (1000 - 2 * db) * drive
      pwm_out = neutral + 1 + (am32_input - 1001) * (pwm_max - neutral - 1) / 999
    else
      am32_input = (1000 - 2 * db) * (1 + drive)
      pwm_out = pwm_min + am32_input * (neutral - pwm_min) / 1000
    end
    return math.floor(Core.clip(pwm_out, pwm_min, pwm_max) + .5)
  end
  function Core.new()
    return {
      env = 0, engaged = false, ready = false, qualified = -1, dwell = 0, last = -1, failed = false, yaw = nil
    }
  end
  function Core.switch(state, position, throttle, rc_ok, dt)
    if not rc_ok then
      state.ready = false
      state.engaged = false
      state.qualified = -1
      state.dwell = 0
      state.last = -1
      state.failed = true
      state.rt = nil
      state.pt = nil
      return false
    end
    local norm_pos = position == 0 and 1 or position
    if state.failed then
      if norm_pos ~= 1 or throttle > .04 then
        state.last = norm_pos
        return false
      end
      state.failed = false
    end
    local env_changed = false
    if norm_pos == 1 then
      state.engaged = false
      state.rt = nil
      state.pt = nil
      local destination = throttle <= .04 and 0 or -1
      state.dwell = destination >= 0 and destination == state.qualified and state.dwell + math.min(dt, .05) or 0
      state.qualified = destination
      state.ready = state.dwell >= .5
    else
      local destination = 0
      local at_neutral = throttle <= .04
      if state.last == 1 and state.ready and at_neutral and destination == state.qualified then
        env_changed = destination ~= state.env
        state.env = 0
        state.engaged = true
        state.yaw = nil
      elseif destination ~= state.env then
        state.engaged = false
      end
      state.ready = false
      state.dwell = 0
    end
    state.last = norm_pos
    return env_changed
  end
  -- WATER inverse: FRD geometry -> [Mx,My,Mz,Up,Forward,Right].
  function Core.inverse(layout, arm, height, torque_ratio, max_force)
    local aug = {}
    for row = 1, 6 do
      aug[row] = {}
      for motor = 1, 12 do
        aug[row][motor] = motor == row + 6 and 1 or 0
      end
    end
    local sin15, cos15 = math.sin(math.rad(15)), math.cos(math.rad(15))
    for motor, m in ipairs(layout) do
      local x, y = arm * math.cos(math.rad(m[1])), arm * math.sin(math.rad(m[1]))
      local axis_x, axis_y, axis_z = sin15 * m[4], sin15 * m[5], -cos15
      local value = {
        y * axis_z + height * axis_y, -height * axis_x - x * axis_z,
        x * axis_y - y * axis_x - m[2] * torque_ratio * axis_z, -axis_z, axis_x, axis_y
      }
      value[1] = value[1] - m[2] * torque_ratio * axis_x
      value[2] = value[2] - m[2] * torque_ratio * axis_y
      for row = 1, 6 do
        aug[row][motor] = max_force * value[row]
      end
    end
    for col = 1, 6 do
      local pivot = col
      for row = col + 1, 6 do
        if math.abs(aug[row][col]) > math.abs(aug[pivot][col]) then pivot = row end
      end
      assert(math.abs(aug[pivot][col]) > 1e-8, 'AW singular allocation matrix')
      aug[col], aug[pivot] = aug[pivot], aug[col]
      local value = aug[col][col]
      for k = 1, 12 do
        aug[col][k] = aug[col][k] / value
      end
      for row = 1, 6 do
        if row ~= col then
          local factor = aug[row][col]
          for k = 1, 12 do
            aug[row][k] = aug[row][k] - factor * aug[col][k]
          end
        end
      end
    end
    local inverse = {}
    for motor = 1, 6 do
      inverse[motor] = {}
      for row = 1, 6 do
        inverse[motor][row] = aug[motor][row + 6]
      end
    end
    return inverse
  end
  function Core.air_basis(inverse, max_force)
    local b = {f = {}, l = {}}
    local scale = 3 * math.sin(math.rad(15)) * max_force
    for i = 1, 6 do
      b.f[i], b.l[i] = inverse[i][5] * scale, inverse[i][6] * scale
      assert(Core.finite(b.f[i]) and Core.finite(b.l[i]), 'AIR invalid geometry basis')
    end
    return b
  end
  function Core.attitude_gain(hover, minimum, maximum)
    assert(Core.finite(hover) and hover > 0 and hover < 1, 'AIR invalid hover estimate')
    local fraction = Core.clip((hover - .30) / .30, 0, 1)
    return minimum + (maximum - minimum) * fraction
  end
  function Core.air_allocate(defs, request, roll, pitch, gain, reserve, basis)
    local T = Core.clip(request.t, 0, 1)
    local margin = math.min(reserve, T * .2)
    local collective_max = math.max(T, Core.clip(request.hover or .2, 0, .5))
    local angle = math.sqrt(roll * roll + pitch * pitch)
    local max_comp = math.rad(10)
    if angle > max_comp then roll = roll * max_comp / angle; pitch = pitch * max_comp / angle end
    local sr, cr, sp, cp = math.sin(roll), math.cos(roll), math.sin(pitch), math.cos(pitch)
    local a, rp, yy, h = {}, {}, {}, {}
    for i, d in ipairs(defs) do
      a[i] = cp * cr + gain * ((basis and basis.f[i] or d[4]) * sp - (basis and basis.l[i] or d[5]) * sr * cp)
      rp[i] = .5 * math.cos(math.rad(d[1] + 90)) * request.r +
         math.cos(math.rad(d[1])) / math.sqrt(3) * request.p
      yy[i] = .5 * d[2] * request.y
      local fx, fy = request.f * T, request.l * T
      local hx = cp * fx
      local hy = sp * sr * fx + cr * fy
      local hz = -sp * cr * fx + sr * fy
      h[i] = gain * ((basis and basis.f[i] or d[4]) * hx + (basis and basis.l[i] or d[5]) * hy) + hz
      assert(a[i] > .1, 'AIR invalid positive collective basis')
    end
    local function interval(s)
      local lo, hi = 0, collective_max
      for i = 1, 6 do
        lo = math.max(lo,(margin - s * rp[i]) / a[i])
        hi = math.min(hi,(1 - reserve - s * rp[i]) / a[i])
      end
      return lo, hi
    end
    local rp_scale = 1
    local lo, hi = interval(1)
    if lo > hi then
      local low, high = 0, 1
      for _ = 1, 14 do
        local mid = (low + high) * .5
        local l, u = interval(mid)
        if l <= u then low = mid else high = mid end
      end
      rp_scale = low; lo, hi = interval(rp_scale)
    end
    local collective = Core.clip(T, math.max(0, lo), math.max(0, hi))
    local out = {}
    for i = 1, 6 do out[i] = a[i] * collective + rp[i] * rp_scale end
    local function room(base, delta)
      local s = 1
      for i = 1, 6 do
        if delta[i] > 1e-10 then s = math.min(s,(1 - reserve - base[i]) / delta[i])
        elseif delta[i] < -1e-10 then s = math.min(s,(margin - base[i]) / delta[i]) end
      end
      return Core.clip(s, 0, 1)
    end
    local yaw_scale = room(out, yy)
    for i = 1, 6 do out[i] = out[i] + yy[i] * yaw_scale end
    local horizontal_scale = room(out, h)
    for i = 1, 6 do
      out[i] = Core.clip(out[i] + h[i] * horizontal_scale, 0, 1)
      assert(Core.finite(out[i]), 'AIR nonfinite allocation')
    end
    return out, {u = collective, requested = T, rp = rp_scale, yaw = yaw_scale, xy = horizontal_scale, margin = margin}
  end
  function Core.air_pose(previous_r, previous_p, target_r, target_p, rate, dt)
    local pn = math.sqrt(previous_r * previous_r + previous_p * previous_p)
    if pn > 30 then previous_r = previous_r * 30 / pn; previous_p = previous_p * 30 / pn end
    local n = math.sqrt(target_r * target_r + target_p * target_p)
    if n > 30 then target_r = target_r * 30 / n; target_p = target_p * 30 / n end
    local dr, dp = target_r - previous_r, target_p - previous_p
    local dn = math.sqrt(dr * dr + dp * dp)
    local scale = dn > 0 and math.min(1, rate * dt / dn) or 1
    return previous_r + scale * dr, previous_p + scale * dp
  end
  function Core.air_actuator(thrust, spin_min, spin_max, expo)
    local shaped
    if math.abs(expo) < 1e-8 then shaped = thrust
    else shaped = (expo - 1 + math.sqrt((1 - expo) ^ 2 + 4 * expo * thrust)) / (2 * expo) end
    return spin_min + (spin_max - spin_min) * Core.clip(shaped, 0, 1)
  end
  return Core
end)()
-- END NUMERICAL CORE

-- 5. AW parameter defaults
local TABLE_KEY = 173
assert(param:add_table(TABLE_KEY, 'AW_', 63), 'AW parameter table unavailable')
local defaults = {
  {'STAGE', 0}, {'TESTM', 0}, {'CONF', 0},
  {'BCAP', .15}, {'ENV_CH', 10}, {'MODE_CH', 9},
  {'RPKP', 1.5}, {'RPKD', .6}, {'YKP', .7},
  {'YKD', .3}, {'UPMAX', 20}, {'XYMAX', 4},
  {'WANG', 10}, {'YRATE', .3}, {'ARM', .42},
  {'HGT', .05}, {'KQ', .02}, {'FMAX', 20}
}
for index = 1, 6 do
  defaults[#defaults + 1] = {'LOW' .. index, 1006}
  defaults[#defaults + 1] = {'HIGH' .. index, 2006}
  defaults[#defaults + 1] = {'NEU' .. index, 1502}
  defaults[#defaults + 1] = {'DB' .. index, 50}
end
defaults[#defaults + 1] = {'LRATE', 10}
defaults[#defaults + 1] = {'LBLEND', .15}
defaults[#defaults + 1] = {'RLOG', 0} -- Optional high-rate command/gyro evidence; no control effect.
local params = {}
for index, entry in ipairs(defaults) do
  assert(param:add_param(TABLE_KEY, index, entry[1], entry[2]), 'AW parameter allocation failed')
  params[entry[1]] = Parameter()
  assert(params[entry[1]]:init('AW_' .. entry[1]), 'AW parameter bind failed')
end
local function get_param(name)
  return params[name]:get()
end
local cfg = {}
for _, entry in ipairs(defaults) do
  cfg[entry[1]] = get_param(entry[1])
end

-- 6. Runtime initialization
local inverse, air_basis
local function init_runtime()
  assert(not arming:is_armed(), 'AW initialize only while disarmed')
  for _, entry in ipairs(defaults) do
    assert(Control.finite(cfg[entry[1]]), 'AW nonfinite parameter ' .. entry[1])
  end
  assert(cfg.RPKP > 0 and cfg.YKP > 0 and cfg.RPKD >= 0 and cfg.YKD >= 0, 'AW invalid attitude gains')
  assert(cfg.UPMAX > 0 and cfg.XYMAX >= 0, 'AW invalid force limits')
  assert(cfg.WANG > 0 and cfg.WANG <= 30 and cfg.YRATE > 0, 'AW invalid water angle/yaw limit')
  assert(cfg.BCAP >= 0 and cfg.BCAP <= .2, 'AW invalid bench cap')
  assert(cfg.ENV_CH == 10 and cfg.MODE_CH == 9, 'AW release requires RC10/RC9')
  -- この機体の配線と較正値を固定し、非武装時にも設定変更を検出する。
  local routing = {}
  local function require_value(key, expected, message)
    assert(param:get(key) == expected, message or ('AW mismatch ' .. key))
    routing[key] = expected
  end
  local rc_message = 'AW RC9_OPTION=300 RC10_OPTION=301 required'
  require_value('RC9_OPTION', 300, rc_message)
  require_value('RC10_OPTION', 301, rc_message)
  for i = 1, 16 do
    if i ~= 9 and i ~= 10 then
      local key = 'RC' .. i .. '_OPTION'
      local option = param:get(key)
      assert(option ~= 300 and option ~= 301, 'AW duplicate RC option')
      routing[key] = option
    end
  end
  for i, axis in ipairs({'ROLL', 'PITCH', 'THROTTLE', 'YAW'}) do
    require_value('RCMAP_' .. axis, i)
  end
  require_value('MOT_PWM_TYPE', 0)
  require_value('MOT_PWM_MIN', 1000)
  require_value('MOT_PWM_MAX', 2000)
  local function check_channel(ch, fn, low, neutral, high)
    local prefix = 'SERVO' .. ch .. '_'
    require_value(prefix .. 'FUNCTION', fn)
    require_value(prefix .. 'MIN', low)
    require_value(prefix .. 'TRIM', neutral)
    require_value(prefix .. 'MAX', high)
    require_value(prefix .. 'REVERSED', 0)
  end
  for i = 1, 6 do
    assert(cfg['LOW' .. i] == 1006 and cfg['NEU' .. i] == 1502 and
      cfg['HIGH' .. i] == 2006 and cfg['DB' .. i] == 50, 'AW ESC calibration mismatch')
    check_channel(i, 93 + i, 1006, 1502, 2006)
    check_channel(i + 8, 32 + i, 1000, 1500, 2000)
  end
  for ch = 1, 32 do
    if ch == 7 or ch == 8 or ch > 14 then
      local name = 'SERVO' .. ch .. '_FUNCTION'
      local fn = param:get(name)
      assert(not fn or not ((fn >= 33 and fn <= 38) or (fn >= 94 and fn <= 99)),
        'AW duplicate motor or script output')
      routing[name] = fn
    end
  end
  assert(cfg.RLOG == 0 or cfg.RLOG == 1, 'AW RLOG must be0 or1')
  assert(cfg.LRATE > 0 and cfg.LRATE <= 30 and cfg.LBLEND >= .05 and cfg.LBLEND <= .5, 'AW invalid lean transition settings')
  local state = Control.new()
  local air_fs_ready = false
  local stop_latched = false
  local level_mode = false
  local was_armed = false
  local log_seq = 0
  local last_log_ms = 0
  local last_ms = millis():tofloat()
  local stage = get_param('STAGE')
  local test_motor = get_param('TESTM')
  local confirmation = get_param('CONF')
  local roll_rc = assert(rc:get_channel(param:get('RCMAP_ROLL')))
  local pitch_rc = assert(rc:get_channel(param:get('RCMAP_PITCH')))
  local yaw_rc = assert(rc:get_channel(param:get('RCMAP_YAW')))
  local throttle_ch = param:get('RCMAP_THROTTLE')
  local throttle_prefix = string.format('RC%d', throttle_ch)
  local rc_min, rc_max, rc_reversed = param:get(throttle_prefix .. '_MIN'),
  param:get(throttle_prefix .. '_MAX'), param:get(throttle_prefix .. '_REVERSED')
  assert(rc_min and rc_max and rc_max - rc_min > 500
    and (rc_reversed == 0 or rc_reversed == 1), 'AW invalid throttle calibration')
  routing.RC3_MIN, routing.RC3_MAX, routing.RC3_REVERSED = rc_min, rc_max, rc_reversed
  local routing_ok = true
  local roll_offset, pitch_offset, was_air_level = 0, 0, false
  local air_pose_r, air_pose_p, air_f, air_l = 0, 0, 0, 0
  local attitude_gain = AIR_ATT_GAIN
  local hover_estimate = assert(param:get('MOT_THST_HOVER'), 'AIR missing hover estimate')
  local gain_quiet_s = 0
  local was_air_on = false
  local air_delay_warned = false
  local handoff_active = false
  local handoff_until = 0
  local last_air_style, last_flight_mode = nil, nil
  local air_diag = {u = 0, requested = 0, rp = 1, yaw = 1, xy = 1}
  local air_guard = {}
  local air_guard_checks = {}
  for _, name in ipairs({'MOT_SPIN_MIN', 'MOT_SPIN_MAX', 'MOT_THST_EXPO', 'MOT_BAT_VOLT_MIN', 'MOT_BAT_VOLT_MAX', 'MOT_BAT_CURR_MAX', 'ATC_ANGLE_MAX'}) do
    local expected = assert(param:get(name), 'AIR missing native setting')
    air_guard[name] = expected
    local p_obj = Parameter()
    assert(p_obj:init(name), 'AIR bind native setting failed: ' .. name)
    air_guard_checks[#air_guard_checks + 1] = {p_obj, expected}
  end
  local immutable_defaults = {}
  for _, entry in ipairs(defaults) do
    local key = entry[1]
    if key ~= 'STAGE' and key ~= 'TESTM' and key ~= 'CONF' and key ~= 'RLOG' then
      immutable_defaults[#immutable_defaults + 1] = {params[key], cfg[key]}
    end
  end
  local p_stage, p_testm, p_conf = params.STAGE, params.TESTM, params.CONF
  local cfg_low, cfg_high, cfg_neu, cfg_db = {}, {}, {}, {}
  for i = 1, 6 do
    cfg_low[i] = cfg['LOW' .. i]
    cfg_high[i] = cfg['HIGH' .. i]
    cfg_neu[i] = cfg['NEU' .. i]
    cfg_db[i] = cfg['DB' .. i]
  end
  local function check_live_drive_guard(sample_ms)
    local commit_now = millis():tofloat()
    local commit_age = commit_now - sample_ms
    local live_armed = arming:is_armed()
    local live_lock = motors:get_interlock()
    local live_estop = SRV_Channels:get_emergency_stop()
    local live_rx = rc:has_valid_input()
    local live_sc = live_rx and rc:get_pwm(10) or nil
    local live_sc_stop = live_rx and live_sc and live_sc >= 900 and live_sc <= 2100 and live_sc <= 1700
    local hard_stop = (not live_armed) or (not live_lock) or live_estop or live_sc_stop
    local stale = (not Control.finite(commit_age)) or commit_age < 0 or commit_age > COMMIT_MAX_AGE_MS
    return stale or hard_stop, hard_stop
  end
  assert(air_guard.MOT_BAT_VOLT_MIN == 0 and air_guard.MOT_BAT_VOLT_MAX == 0 and air_guard.MOT_BAT_CURR_MAX == 0,
     'AIR v05 requires audited compensation settings')
  assert(Control.finite(hover_estimate) and hover_estimate > 0 and hover_estimate < 1, 'AIR invalid hover estimate')
  assert(air_guard.MOT_SPIN_MIN >= 0 and air_guard.MOT_SPIN_MIN < air_guard.MOT_SPIN_MAX
    and air_guard.MOT_SPIN_MAX <= 1 and math.abs(air_guard.MOT_THST_EXPO) <= 1, 'AIR invalid motor limits')
  assert(not arming:is_armed(), 'AW disarm before init')
  for index = 1, 6 do SRV_Channels:set_output_scaled(93 + index, 0) end
  attitude_control:set_offset_roll_pitch(0, 0)
  for index, m in ipairs(layout) do
    Motors_6DoF:add_motor(index - 1, 0.5 * math.cos(math.rad(m[1] + 90)),
      math.cos(math.rad(m[1])) / sqrt3, 0.5 * m[2], OBSERVER_UP, OBSERVER_XY * m[4],
      OBSERVER_XY * m[5], false, m[3])
  end
  assert(Motors_6DoF:init(6), "Tilt15: motor init failed")
  local last_reason = -1
  -- 通知例外で出力更新を中断させない。停止したログだけを以後スキップする。
  local function send_message(severity, message)
    gcs:send_text(severity, message)
  end
  local function notify(severity, message)
    pcall(send_message, severity, message)
  end
  local disabled = {}
  local function diagnostic(label, fn, ...)
    if not disabled[label] and not pcall(fn, ...) then
      disabled[label] = true
      notify(4, label .. ' disabled: diagnostic log error')
    end
  end
  local function fast_log(sequence, environment, level, outputs)
    if get_param('RLOG') ~= 1 then return end
    local gyro = ahrs:get_gyro()
    logger:write('AWRT', 'Seq,Env,Lev,P1,P2,P3,P4,P5,P6,GX,GY,GZ',
      'HBBHHHHHHfff', sequence, environment, level and 1 or 0,
      outputs[1], outputs[2], outputs[3], outputs[4], outputs[5], outputs[6],
      gyro:x(), gyro:y(), gyro:z())
  end
  local function log_state(out_on, thr, sc)
    logger:write('AWST', 'Env,Lev,V,Ready,T,Scale,Seq', 'BBBBffH', state.env, level_mode and 1 or 0,
      out_on and 1 or 0, state.ready and 1 or 0, thr, sc, log_seq)
  end
  local function log_gain(nat_hov, g_tgt)
    logger:write('AWGN', 'Native,Est,Target,Gain', 'ffff', nat_hov, hover_estimate, g_tgt, attitude_gain)
  end
  local function log_allocation()
    logger:write('AWAL', 'Req,U,RP,Yaw,XY,F,L,NF,NL', 'fffffffff',
      air_diag.requested, air_diag.u, air_diag.rp, air_diag.yaw, air_diag.xy,
      air_f, air_l, motors:get_forward(), motors:get_lateral())
  end
  local function log_offset()
    logger:write('AWAR', 'OR,OP,Trans', 'fff', roll_offset, pitch_offset, handoff_active and 1 or 0)
  end
  local function log_control()
    logger:write('AWCT', 'R,P,Y,RT,PT,Up,Gain', 'fffffff', roll_rc:norm_input_dz(), pitch_rc:norm_input_dz(),
      yaw_rc:norm_input_dz(), state.rt or 0, state.pt or 0, state.up or 0, state.gain or 0)
  end
  local function log_diagnostic(rsn, rc_v, air_ho, outputs)
    logger:write('AWDG', 'Stage,Fault,RC,Hand,P1,P2,P3,P4,P5,P6', 'BBBBHHHHHH', stage,
      rsn, rc_v and 1 or 0, air_ho and 1 or 0, outputs[1],
      outputs[2], outputs[3], outputs[4], outputs[5], outputs[6])
  end

  -- 8. Periodic control (AIR100Hz; STOP/WATER/BENCH50Hz)
  local function update()

    -- 8.1 Permission and configuration
    local now_ms = millis():tofloat()
    local dt = (now_ms - last_ms) * .001
    last_ms = now_ms
    local armed = arming:is_armed()
    local native_hover = assert(param:get('MOT_THST_HOVER'), 'AIR missing learned hover')
    -- Local gain estimate only: never writes MOT_THST_HOVER or a native PID.
    if not armed then
      hover_estimate, gain_quiet_s = native_hover, 0
    else
      local mode = vehicle:get_mode()
      local pwm = rc:get_pwm(throttle_ch)
      local mid = pwm and math.abs(Control.throttle(pwm, rc_min, rc_max, rc_reversed) - .5) <= .04
      local collective = motors:get_throttle()
      local eligible = Control.finite(collective) and collective > .03 and was_air_on and not handoff_active and now_ms >= handoff_until + 1000
        and rc:has_valid_input() and (mode == 0 or ((mode == 2 or mode == 5 or mode == 16) and mid))
        and motors:get_spool_state() >= 2 and Control.finite(dt) and dt > 0 and dt <= .1
      local velocity = eligible and ahrs:get_velocity_NED()
      local r, p = ahrs:get_roll_rad(), ahrs:get_pitch_rad()
      local gyro = ahrs:get_gyro()
      eligible = velocity and Control.finite(velocity:z()) and math.abs(velocity:z()) < .15
        and math.abs(r) < math.rad(35) and math.abs(p) < math.rad(35)
        and Control.finite(gyro:x()) and Control.finite(gyro:y()) and Control.finite(gyro:z())
        and math.abs(gyro:x()) < math.rad(20) and math.abs(gyro:y()) < math.rad(20)
        and math.abs(gyro:z()) < math.rad(20)
      gain_quiet_s = eligible and math.min(2, gain_quiet_s + dt) or 0
      if gain_quiet_s >= 2 then
        local sample = Control.clip(collective * math.cos(r) * math.cos(p), 0, 1)
        hover_estimate = hover_estimate + dt / (5 + dt) * (sample - hover_estimate)
      end
    end
    local hover_for_gain = hover_estimate
    local gain_target = Control.attitude_gain(hover_for_gain, AIR_ATT_GAIN, AIR_ATT_GAIN_HIGH)
    if not armed then
      attitude_gain = gain_target
    elseif Control.finite(dt) and dt > 0 and dt <= .1 then
      attitude_gain = Control.slew(attitude_gain, gain_target, ATT_GAIN_SLEW_RATE * dt)
    end
    local interlocked = motors:get_interlock()
    local new_stage = p_stage:get()
    local cur_testm = p_testm:get()
    local cur_conf = p_conf:get()
    local commissioning_changed = armed and (new_stage ~= stage or cur_testm ~= test_motor
      or cur_conf ~= confirmation)
    if not armed then
      stage = new_stage
      test_motor = cur_testm
      confirmation = cur_conf
    end
    -- 配線の不一致は再起動まで保持する。飛行中の全項目再走査は行わない。
    if routing_ok and (not armed or not was_armed) then
      for key, expected in pairs(routing) do
        if param:get(key) ~= expected then routing_ok = false; break end
      end
    end
    local config_ok = routing_ok and not commissioning_changed
    for i = 1, #air_guard_checks do
      local item = air_guard_checks[i]
      if item[1]:get() ~= item[2] then config_ok = false end
    end
    for i = 1, #immutable_defaults do
      local item = immutable_defaults[i]
      if item[1]:get() ~= item[2] then config_ok = false end
    end
    local commissioned = (stage == 1 and test_motor >= 1 and test_motor <= 6
      and test_motor % 1 == 0) or (stage == 2 and test_motor == 0 and confirmation == 47215)
    local reason = not config_ok and 7 or not commissioned and 1 or 0
    if reason == 0 then
      arming:set_aux_auth_passed(auth_id)
    else
      arming:set_aux_auth_failed(auth_id, reason == 7 and 'AW: configuration changed, disarm/reboot'
        or 'AW: STAGE0 or commissioning incomplete')
    end
    if not armed and was_armed then
      state = Control.new()
      air_fs_ready = false
      stop_latched = false
    end
    was_armed = armed

    -- 8.2 Radio and AIR / STOP / WATER state
    local throttle_pwm = rc:get_pwm(throttle_ch)
    local sc_pwm = rc:get_pwm(10)
    local sd_pwm = rc:get_pwm(9)
    -- 受信断で残る値と、受信中に有効な STOP が選ばれた場合を分ける。
    local receiver_ok = rc:has_valid_input()
    local sc_ok = receiver_ok and sc_pwm and sc_pwm >= 900 and sc_pwm <= 2100
    local throttle_ok = receiver_ok and throttle_pwm and throttle_pwm >= rc_min - 30
      and throttle_pwm <= rc_max + 30
    local rc_ok = not not (throttle_ok and sc_ok and sd_pwm and sd_pwm >= 900 and sd_pwm <= 2100)
    local timing_ok = Control.finite(dt) and dt > 0 and dt <= .1
    if was_air_on and Control.finite(dt) and dt > AIR_DELAY_WARN_S and not air_delay_warned then
      air_delay_warned = true
      notify(4, 'AW AIR delay >25ms')
    end
    local throttle = throttle_pwm and Control.throttle(throttle_pwm, rc_min, rc_max, rc_reversed) or 0
    local sc_position = sc_pwm and (sc_pwm > 1700 and 2 or 1) or -1
    local estop = SRV_Channels:get_emergency_stop()
    if not armed or not interlocked or estop or not timing_ok or not config_ok or not commissioned then
      Control.switch(state, -1, throttle, false, 0)
      air_fs_ready = false
      if not armed or not interlocked or estop then stop_latched = true end
    else
      if sc_ok and sc_position ~= 2 then
        air_fs_ready = false
        stop_latched = true
      end
      local env_changed = Control.switch(state, sc_position, throttle, rc_ok, dt)
      if rc_ok and state.engaged and not state.failed and sc_ok and sc_position == 2 then
        stop_latched = false
      end
      if env_changed then notify(6, state.env == 0 and 'AW: AIR' or 'AW: WATER') end
    end

    -- 8.3 Native failsafe and immediate SD selection
    local air_handover = stage == 2 and armed and state.env == 0 and air_fs_ready
      and not stop_latched and (not rc_ok or state.failed)
    if rc_ok and not air_handover then
      if sd_pwm < 1300 then
        level_mode = false
      elseif sd_pwm > 1700 then
        level_mode = true
      end
    end
    if air_handover then level_mode = false end
    local air_on = state.env == 0 and stage == 2 and armed and interlocked and commissioned and config_ok and timing_ok and
      not estop and ((rc_ok and state.engaged and not state.failed) or air_handover)
    -- SD selection is immediate; only the handoff target is slew limited.
    if air_on then
      local native_mode = vehicle:get_mode()
      local raw_r = ahrs:get_roll_rad()
      local raw_p = ahrs:get_pitch_rad()
      local cur_r_deg = Control.finite(raw_r) and math.deg(raw_r) or 0
      local cur_p_deg = Control.finite(raw_p) and math.deg(raw_p) or 0
      local raw_fwd = motors:get_forward()
      local raw_lat = motors:get_lateral()
      local safe_fwd = Control.finite(raw_fwd) and Control.clip(raw_fwd, -1, 1) or 0
      local safe_lat = Control.finite(raw_lat) and Control.clip(raw_lat, -1, 1) or 0
      local steady_lean_mode_only = was_air_on and not level_mode and last_air_style == false
        and not handoff_active and math.abs(air_f) < 1e-4 and math.abs(air_l) < 1e-4
      if not was_air_on or last_air_style ~= level_mode
        or (last_flight_mode ~= native_mode and not steady_lean_mode_only) then
        handoff_active = true
        handoff_until = now_ms + 100
      end
      last_air_style, last_flight_mode = level_mode, native_mode
      if not was_air_on then
        air_pose_r = cur_r_deg
        air_pose_p = cur_p_deg
        air_f, air_l = 0, 0
      end
      local latent_r = math.deg(math.asin(safe_lat))
      local latent_p = -math.deg(math.asin(safe_fwd))
      local wanted_r = level_mode and 0 or latent_r
      local wanted_p = level_mode and 0 or latent_p
      local target_norm = math.sqrt(wanted_r * wanted_r + wanted_p * wanted_p)
      if target_norm > 30 then wanted_r = wanted_r * 30 / target_norm; wanted_p = wanted_p * 30 / target_norm end
      if handoff_active then
        air_pose_r, air_pose_p = Control.air_pose(air_pose_r, air_pose_p, wanted_r, wanted_p, HANDOFF_RATE, dt)
        local gap = math.sqrt((wanted_r - air_pose_r) ^ 2 + (wanted_p - air_pose_p) ^ 2)
        if now_ms >= handoff_until and gap < .001 then handoff_active = false end
      else
        air_pose_r, air_pose_p = wanted_r, wanted_p
      end
      local want_f = level_mode and safe_fwd or 0
      local want_l = level_mode and safe_lat or 0
      local alpha = dt / (XY_TIME_CONSTANT + dt)
      air_f = Control.slew(air_f, air_f + (want_f - air_f) * alpha, XY_SLEW_RATE * dt)
      air_l = Control.slew(air_l, air_l + (want_l - air_l) * alpha, XY_SLEW_RATE * dt)
      roll_offset, pitch_offset = air_pose_r, air_pose_p
      -- Steady LEAN uses native angle inputs directly, without a Lua round trip.
      if not level_mode and not handoff_active then
        air_pose_r = cur_r_deg
        air_pose_p = cur_p_deg
        roll_offset, pitch_offset = 0, 0
      end
    else
      roll_offset, pitch_offset = 0, 0
      air_f, air_l = 0, 0
      handoff_active = false
      last_air_style, last_flight_mode = nil, nil
    end
    was_air_on = not not air_on
    was_air_level = level_mode and air_on
    local translation_enabled = air_on and (level_mode or handoff_active)
    attitude_control:set_forward_enable(translation_enabled)
    attitude_control:set_lateral_enable(translation_enabled)
    attitude_control:set_offset_roll_pitch(roll_offset, pitch_offset)

    -- 8.4 Output permission
    local outputs_on = armed and interlocked and commissioned and config_ok
      and timing_ok and not estop and ((rc_ok and state.engaged and not state.failed) or air_handover)
    if state.env ~= 0 then
      outputs_on = false
      reason = 5
      Control.switch(state, -1, throttle, false, 0)
    end
    if not rc_ok and not air_handover then
      outputs_on = false
      reason = 3
    end
    if estop then
      outputs_on = false
      reason = 4
    end
    if not timing_ok then
      outputs_on = false
      reason = 6
    end
    if armed and not interlocked and reason == 0 then reason = 10 end
    -- AIR-ONLY: WATER (state.env == 1) branch is structurally disabled above.

    -- 8.5 BENCH / WATER / AIR commands
    local commands, scale = {}, 1
    if stage == 1 then
      local bench_drive = outputs_on and state.env == 0 and Control.clip(throttle, 0, 1) or 0
      bench_drive = bench_drive * Control.clip(cfg.BCAP, 0, .2)
      for index = 1, 6 do
        commands[index] = index == test_motor and bench_drive or 0
      end
    else
      state.yaw = nil
      local spool = motors:get_spool_state()
      if outputs_on and state.env == 0 and spool >= 2 and
        not (throttle_ok and vehicle:get_mode() == 0 and throttle <= .01) then
        local eas = ahrs:get_EAS2TAS()
        local rho = eas > 0 and 1 / (eas * eas) or 1
        local comp = (rho > .3 and rho < 1.5) and 1 / Control.clip(rho, .5, 1.25) or 1
        local req = {r = (motors:get_roll() + motors:get_roll_ff()) * comp * attitude_gain,
             p = (motors:get_pitch() + motors:get_pitch_ff()) * comp * attitude_gain,
             y = (motors:get_yaw() + motors:get_yaw_ff()) * comp * attitude_gain,
             t = motors:get_throttle() * comp, f = air_f, l = air_l,
             hover = native_hover}
        -- Body-frame AIR; native PID corrects attitude.
        local cr = 0
        local cp = 0
        local thrust
        thrust, air_diag = Control.air_allocate(layout, req, cr, cp, AIR_XY_GAIN, THRUST_RESERVE, air_basis)
        for index = 1, 6 do
          commands[index] = Control.air_actuator(thrust[index],
            air_guard.MOT_SPIN_MIN, air_guard.MOT_SPIN_MAX, air_guard.MOT_THST_EXPO)
        end
        local rp_limited = air_diag.rp < .999
        motors:set_external_limits(rp_limited, rp_limited, air_diag.yaw < .999,
          req.t <= 0 or air_diag.u > Control.clip(req.t, 0, 1) + .001,
          air_diag.u < Control.clip(req.t, 0, 1) - .001)
      else
        for index = 1, 6 do commands[index] = 0 end
        motors:set_external_limits(false, false, false, false, false)
        air_diag = {u = 0, requested = 0, rp = 1, yaw = 1, xy = 1}
      end
    end
    if state.env ~= 0 or stage ~= 2 then motors:set_external_limits(false, false, false, false, false) end

    -- 8.6 AM32 conversion and six MAIN outputs
    local outputs = {}
    for index = 1, 6 do
      assert(Control.finite(commands[index]), 'AW nonfinite motor command')
      local neu = cfg_neu[index]
      local pwm_val = Control.pwm(commands[index], cfg_low[index], cfg_high[index], neu, cfg_db[index])
      -- AIR-ONLY防御: 可逆AM32の逆転域（< NEU）を構造的に禁止する。
      if pwm_val < neu then pwm_val = neu end
      outputs[index] = pwm_val
    end
    -- Pre-Commit Guard: 遅延・STOP・禁止遷移を6軸書込み直前で再確認する（純正Lua単独の限界は残る）。
    local want_drive = false
    for index = 1, 6 do
      if outputs[index] ~= cfg_neu[index] then want_drive = true; break end
    end
    local commit_stale = false
    if want_drive then
      local tripped, hard_stop = check_live_drive_guard(now_ms)
      if tripped or stop_latched then
        commit_stale = true
        for index = 1, 6 do outputs[index] = cfg_neu[index] end
        if hard_stop then
          air_fs_ready = false
          stop_latched = true
          Control.switch(state, -1, throttle, false, 0)
        end
        if reason == 0 then reason = 6 end
      end
    end
    -- 全6値の変換が完了するまで、先頭チャンネルにも書き込まない。
    -- 軸間 Inter-Write Guard + Post-Write Guard: 駆動書込み中にSTOP/遅延/禁止遷移を検知した場合、
    -- 残軸への旧駆動書込みを即座に中止し、同一周期内で全6軸を中立(NEU)へ上書きする。
    -- 構造的限界: 純正4.7.2の逐次APIでは書込み中〜上書き前の400Hz tick割込みによる6軸混在・一時出力はゼロに保証できない。
    if routing_ok then
      local aborted_mid_write = false
      local abort_hard_stop = false
      if want_drive and not commit_stale then
        for index = 1, 6 do
          if index > 1 then
            local mid_tripped, mid_hard_stop = check_live_drive_guard(now_ms)
            if mid_tripped then
              aborted_mid_write = true
              abort_hard_stop = mid_hard_stop
              break
            end
          end
          SRV_Channels:set_output_pwm_chan_timeout(index - 1, outputs[index], 60)
        end
        if not aborted_mid_write then
          local post_tripped, post_hard_stop = check_live_drive_guard(now_ms)
          if post_tripped then
            aborted_mid_write = true
            abort_hard_stop = post_hard_stop
          end
        end
        if aborted_mid_write then
          commit_stale = true
          for index = 1, 6 do
            outputs[index] = cfg_neu[index]
            SRV_Channels:set_output_pwm_chan_timeout(index - 1, outputs[index], 60)
          end
          if abort_hard_stop then
            air_fs_ready = false
            stop_latched = true
            Control.switch(state, -1, throttle, false, 0)
          end
          if reason == 0 then reason = 6 end
        end
      else
        for index = 1, 6 do
          SRV_Channels:set_output_pwm_chan_timeout(index - 1, outputs[index], 60)
        end
      end
    end
    -- AIR で最初の非中立指令を書いた後に限り、受信断時の退避を許可する。
    -- 一時的な低スロットルやスプール低下は着地の証拠にならない。
    -- 地上でも、有効な STOP・AIR 離脱・禁止条件で失効するまでは許可が残る。
    if air_on and outputs_on and not commit_stale and not air_fs_ready then
      for i = 1, 6 do
        if outputs[i] > cfg_neu[i] then air_fs_ready = true; break end
      end
    end
    if outputs_on and air_handover then reason = 9 end

    -- 8.7 Status and diagnostic logs
    if reason ~= last_reason then
      if reason ~= 0 then notify(4, 'AW status ' .. reason) end
      last_reason = reason
    end
    log_seq = (log_seq + 1) % 65536
    if stage == 2 and armed then
      diagnostic('AWRT', fast_log, log_seq, state.env, level_mode, outputs)
    end
    if now_ms - last_log_ms >= 100 then
      last_log_ms = now_ms
      diagnostic('AWST', log_state, outputs_on, throttle, scale)
      diagnostic('AWGN', log_gain, native_hover, gain_target)
      diagnostic('AWAL', log_allocation)
      diagnostic('AWAR', log_offset)
      diagnostic('AWCT', log_control)
      diagnostic('AWDG', log_diagnostic, reason, rc_ok, air_handover, outputs)
    end
    return update, air_on and 10 or 20
  end
  motors:set_frame_string('Lua AW472 AIR v18 AIR-ONLY C5')
  notify(6, 'AW472 AIR v18 AIR-ONLY C5 ready; DECOUPLED XY')
  return update, 20
end

-- 逆行列の計算と配線検査を別の周期にして、1回の命令数を抑える。
-- 補助アーム検査は拒否のまま。登録前の非武装確認も省略しない。
local function prepare_geometry()
  assert(not arming:is_armed(), 'AW initialize only while disarmed')
  assert(cfg.ARM > .05 and cfg.ARM < 2 and cfg.HGT >= 0 and cfg.HGT < 1 and cfg.KQ >= 0 and cfg.KQ < 1
    and cfg.FMAX > 1 and cfg.FMAX < 300, 'AW invalid geometry')
  inverse = Control.inverse(layout, cfg.ARM, cfg.HGT, cfg.KQ, cfg.FMAX)
  air_basis = Control.air_basis(inverse, cfg.FMAX)
  return init_runtime, 20
end
return prepare_geometry, 20
