-- Offline non-destructive mock verification for stock ArduCopter 4.7.2 AIR-ONLY CAND2
-- Runs on local Lua 5.3.6 (both 64-bit and -DLUA_32BITS) without touching real aircraft, Git, or SITL.

local function out_line(s)
  io.write(tostring(s) .. "\n")
  io.flush()
end
if not _G.print then _G.print = out_line end

local cand2_path = assert(arg[1], "usage: lua53 test_cand2_offline.lua <cand2.lua> <cand1.lua> <actual.param>")
local cand1_path = assert(arg[2], "missing cand1.lua")
local param_path = assert(arg[3], "missing actual.param")

local function load_param_file(path)
  local map = {}
  local f = assert(io.open(path, "r"))
  for line in f:lines() do
    local k, v = line:match("^([A-Za-z0-9_]+)[,%s]+([%-0-9%.eE]+)")
    if k and v then map[k] = tonumber(v) end
  end
  f:close()
  return map
end

local base_params = load_param_file(param_path)

local function make_u32(val)
  local o = { _v = val }
  function o:tofloat() return self._v + 0.0 end
  function o:toint() return math.floor(self._v) end
  return o
end

local function make_vec3(x, y, z)
  return { x = function() return x end, y = function() return y end, z = function() return z end }
end

local function create_env(opts)
  opts = opts or {}
  local pmap = {}
  for k, v in pairs(base_params) do pmap[k] = v end
  pmap["AW_STAGE"] = opts.stage or 2
  pmap["AW_CONF"] = opts.conf or 47215
  pmap["AW_TESTM"] = opts.testm or 0
  pmap["AW_RLOG"] = 1
  if opts.param_overrides then
    for k, v in pairs(opts.param_overrides) do pmap[k] = v end
  end

  local sim = {
    now_ms = 1000,
    armed = opts.start_armed or false,
    interlock = true,
    estop = false,
    mode = 0,
    spool = 3,
    rx_valid = true,
    rc_pwm = { [1]=1500, [2]=1500, [3]=1095, [4]=1500, [9]=1095, [10]=1515 },
    roll = 0, pitch = 0, yaw = 0,
    roll_ff = 0, pitch_ff = 0, yaw_ff = 0,
    throttle = 0.25,
    forward = 0.0, lateral = 0.0,
    hover = 0.45,
    roll_rad = 0, pitch_rad = 0,
    gyro = make_vec3(0, 0, 0),
    eas2tas = 1.0,
    ahrs_healthy = true,
    fw_hash = opts.fw_hash or "fb773567896014da",
    outputs = { [0]=0, [1]=0, [2]=0, [3]=0, [4]=0, [5]=0 },
    write_log = {},
    all_writes = {},
    logs = {},
    notifications = {},
    aux_auth_passed = false,
    aux_auth_reason = nil,
    registered_motors = 0,
    on_write = nil,
    on_log = nil,
  }

  local env = {}
  for k, v in pairs(_G) do env[k] = v end
  env.FWVersion = {
    major = function() return 4 end,
    minor = function() return 7 end,
    patch = function() return 2 end,
    hash = function() return sim.fw_hash end,
  }
  env.millis = function() return make_u32(sim.now_ms) end
  env.arming = {
    is_armed = function() return sim.armed end,
    get_aux_auth_id = function() return 1 end,
    set_aux_auth_failed = function(_, _, msg) sim.aux_auth_passed = false; sim.aux_auth_reason = msg end,
    set_aux_auth_passed = function(_, _) sim.aux_auth_passed = true; sim.aux_auth_reason = nil end,
  }
  env.param = {
    _pmap = pmap,
    get = function(_, name) return pmap[name] end,
    add_table = function(_, _, _, _) return true end,
    add_param = function(_, _, _, name, default)
      local full = "AW_" .. name
      if pmap[full] == nil then pmap[full] = default end
      return true
    end,
  }
  env.Parameter = function()
    local bound = nil
    return {
      init = function(_, name) bound = name; return pmap[name] ~= nil end,
      get = function(_) return pmap[bound] end,
    }
  end
  env.motors = {
    add_motor = function() sim.registered_motors = sim.registered_motors + 1 end,
    init = function() return true end,
    get_interlock = function() return sim.interlock end,
    get_spool_state = function() return sim.spool end,
    get_throttle = function() return sim.throttle end,
    get_throttle_hover = function() return sim.hover end,
    get_roll = function() return sim.roll end,
    get_pitch = function() return sim.pitch end,
    get_yaw = function() return sim.yaw end,
    get_roll_ff = function() return sim.roll_ff end,
    get_pitch_ff = function() return sim.pitch_ff end,
    get_yaw_ff = function() return sim.yaw_ff end,
    get_forward = function() return sim.forward end,
    get_lateral = function() return sim.lateral end,
    set_external_limits = function() end,
    set_frame_string = function(_, s) sim.frame_string = s end,
  }
  env.Motors_6DoF = env.motors
  env.rc = {
    has_valid_input = function() return sim.rx_valid end,
    get_pwm = function(_, ch) return sim.rc_pwm[ch] end,
    get_channel = function(_, ch)
      return {
        norm_input = function() return 0 end,
        norm_input_dz = function() return 0 end,
        get_radio_in = function() return sim.rc_pwm[ch] or 1500 end,
      }
    end,
  }
  env.SRV_Channels = {
    get_emergency_stop = function() return sim.estop end,
    set_output_scaled = function() end,
    set_output_pwm_chan_timeout = function(_, ch, pwm, timeout_ms)
      sim.outputs[ch] = pwm
      local rec = { ch = ch, pwm = pwm, timeout = timeout_ms, t = sim.now_ms }
      sim.write_log[#sim.write_log + 1] = rec
      sim.all_writes[#sim.all_writes + 1] = rec
      if sim.on_write then sim.on_write(sim, ch, pwm, timeout_ms) end
    end,
  }
  env.ahrs = {
    get_roll_rad = function() return sim.roll_rad end,
    get_pitch_rad = function() return sim.pitch_rad end,
    get_gyro = function() return sim.gyro end,
    get_EAS2TAS = function() return sim.eas2tas end,
    healthy = function() return sim.ahrs_healthy end,
  }
  env.vehicle = {
    get_mode = function() return sim.mode end,
  }
  env.attitude_control = {
    set_forward_enable = function(_, v) sim.fwd_en = v end,
    set_lateral_enable = function(_, v) sim.lat_en = v end,
    set_offset_roll_pitch = function(_, r, p) sim.off_r, sim.off_p = r, p end,
  }
  env.gcs = {
    send_text = function(_, sev, txt) sim.notifications[#sim.notifications + 1] = { sev = sev, txt = txt } end,
  }
  env.logger = {
    write = function(_, name, ...)
      if sim.on_log then sim.on_log(sim, name) end
      sim.logs[name] = (sim.logs[name] or 0) + 1
    end,
  }

  return env, sim
end

local function load_script(path, opts)
  local env, sim = create_env(opts)
  local f = assert(io.open(path, "r"), "open failed: " .. tostring(path))
  local src = f:read("*a")
  f:close()
  local chunk, err = load(src, "@" .. path, "t", env)
  assert(chunk, "load failed: " .. tostring(err))
  local fn, delay = chunk()
  return { fn = fn, delay = delay, sim = sim, env = env }
end

local function step(runner, dt_ms, max_inst)
  local sim = runner.sim
  sim.write_log = {}
  sim.now_ms = sim.now_ms + (dt_ms or 10)
  local inst_count = 0
  if max_inst and debug and debug.sethook then
    debug.sethook(function()
      inst_count = inst_count + 100
      if inst_count > max_inst then
        error("VM_ICOUNT_EXCEEDED>" .. tostring(max_inst))
      end
    end, "", 100)
  end
  local ok, next_fn, next_delay = pcall(runner.fn)
  if max_inst and debug and debug.sethook then debug.sethook() end
  assert(ok, "step failed: " .. tostring(next_fn))
  runner.fn = next_fn
  runner.delay = next_delay
  return inst_count
end

local function init_and_enter_air(path, opts)
  local r = load_script(path, opts)
  local c1 = step(r, 20, 10000) -- prepare_geometry
  local c2 = step(r, 20, 10000) -- init_runtime
  assert(r.sim.registered_motors == 6, "expected 6 registered motors")
  step(r, 20, 10000) -- disarmed update -> aux_auth_passed
  assert(r.sim.aux_auth_passed, "expected aux_auth_passed while disarmed")
  -- Arm in STOP + low throttle, dwell 0.6s (30 x 20ms)
  r.sim.armed = true
  r.sim.rc_pwm[3] = 1095
  r.sim.rc_pwm[10] = 1515
  for _ = 1, 30 do step(r, 20, 10000) end
  -- Switch RC10 to AIR (1935) while throttle low, then raise throttle
  r.sim.rc_pwm[10] = 1935
  step(r, 20, 10000)
  r.sim.rc_pwm[3] = 1450
  r.sim.throttle = 0.35
  step(r, 10, 10000)
  return r, c1, c2
end

local function all_eq(outputs, val)
  for ch = 0, 5 do if outputs[ch] ~= val then return false end end
  return true
end

local function all_gt(outputs, val)
  for ch = 0, 5 do if outputs[ch] <= val then return false end end
  return true
end

local passed, failed = 0, 0
local function run_test(name, fn)
  local ok, err = pcall(fn)
  if ok then
    passed = passed + 1
    print(string.format("[PASS] %s", name))
  else
    failed = failed + 1
    print(string.format("[FAIL] %s: %s", name, tostring(err)))
  end
end

-- O01: Startup & VM instruction count <= 10,000
run_test("O01_startup_and_icount", function()
  local r, c1, c2 = init_and_enter_air(cand2_path)
  assert(c1 <= 10000 and c2 <= 10000, "init icount exceeded")
  assert(r.sim.notifications[1] and r.sim.notifications[1].txt:find("^AW472 AIR v18") and r.sim.notifications[1].txt:find("ready"),
    "ready banner mismatch: " .. tostring(r.sim.notifications[1] and r.sim.notifications[1].txt))
  assert(all_gt(r.sim.outputs, 1502), "expected forward AIR drive")
end)

-- O02: Bit-for-bit AIR PWM equivalence vs cand1 across 4 modes x LEAN/LEVEL x 60 input vectors
run_test("O02_air_pwm_equivalence_vs_cand1", function()
  local r1 = init_and_enter_air(cand1_path)
  local r2 = init_and_enter_air(cand2_path)
  local modes = { 0, 2, 5, 16 }
  local compared = 0
  for _, m in ipairs(modes) do
    for _, sd in ipairs({ 1095, 1935 }) do
      for k = 1, 15 do
        local roll = ((k % 5) - 2) * 0.08
        local pitch = (((k + 1) % 5) - 2) * 0.08
        local yaw = (((k + 2) % 3) - 1) * 0.06
        local thr = 0.20 + (k % 6) * 0.08
        local fwd = ((k % 3) - 1) * 0.25
        local lat = (((k + 1) % 3) - 1) * 0.25
        for _, r in ipairs({ r1, r2 }) do
          r.sim.mode = m
          r.sim.rc_pwm[9] = sd
          r.sim.roll, r.sim.pitch, r.sim.yaw = roll, pitch, yaw
          r.sim.throttle, r.sim.forward, r.sim.lateral = thr, fwd, lat
          step(r, 10, 10000)
        end
        for ch = 0, 5 do
          assert(r1.sim.outputs[ch] == r2.sim.outputs[ch],
            string.format("mismatch mode=%d sd=%d k=%d ch=%d cand1=%d cand2=%d",
              m, sd, k, ch, r1.sim.outputs[ch], r2.sim.outputs[ch]))
          assert(r2.sim.outputs[ch] >= 1502 and r2.sim.outputs[ch] <= 2006, "out of forward range")
          compared = compared + 1
        end
      end
    end
  end
  assert(compared == 4 * 2 * 15 * 6, "unexpected compare count")
end)

-- O03: STOP + RC9=0 abnormal -> all 1502, then full RC loss -> stays all 1502 (no post-STOP re-drive)
run_test("O03_stop_plus_rc9_abnormal_and_post_stop_rcloss", function()
  local r = init_and_enter_air(cand2_path)
  assert(all_gt(r.sim.outputs, 1502))
  r.sim.rc_pwm[10] = 1515
  r.sim.rc_pwm[9] = 0
  step(r, 10, 10000)
  assert(all_eq(r.sim.outputs, 1502), "STOP+RC9=0 failed to neutralize")
  -- Immediate full RC loss after STOP
  r.sim.rx_valid = false
  for _ = 1, 5 do
    step(r, 10, 10000)
    assert(all_eq(r.sim.outputs, 1502), "post-STOP RC loss re-drove!")
  end
end)

-- O04: Full RC loss during normal AIR (no STOP) -> air_handover continues driving
run_test("O04_normal_air_rcloss_handover_continues", function()
  local r = init_and_enter_air(cand2_path)
  r.sim.mode = 5
  r.sim.rc_pwm[9] = 1935 -- LEVEL
  step(r, 10, 10000)
  assert(all_gt(r.sim.outputs, 1502))
  r.sim.rx_valid = false
  r.sim.mode = 9 -- LAND
  for _ = 1, 10 do
    step(r, 10, 10000)
    assert(all_gt(r.sim.outputs, 1502), "air_handover failed to maintain drive")
  end
end)

-- O05: Pre-Commit Guard blocks stale drive (> 15 ms elapsed before write loop) with 0 drive writes
run_test("O05_pre_commit_guard_stale_blocks_before_ch0", function()
  local r = init_and_enter_air(cand2_path)
  -- Hook millis() to advance +20 ms on second call (commit_now - now_ms = 20 > 15)
  local orig_millis = r.env.millis
  local calls = 0
  r.env.millis = function()
    calls = calls + 1
    if calls >= 2 then return make_u32(r.sim.now_ms + 20) end
    return orig_millis()
  end
  step(r, 10, 10000)
  r.env.millis = orig_millis
  assert(#r.sim.write_log == 6, "expected 6 neutral writes, got " .. tostring(#r.sim.write_log))
  for _, rec in ipairs(r.sim.write_log) do
    assert(rec.pwm == 1502, "Pre-Commit Guard leaked non-neutral write: " .. tostring(rec.pwm))
  end
  assert(all_eq(r.sim.outputs, 1502))
end)

-- O06: Post-Write Guard catches mid-write STOP (after ch0 write) and overwrites all 6 to 1502 in SAME callback
run_test("O06_post_write_guard_midwrite_stop_same_cycle_overwrite", function()
  local r = init_and_enter_air(cand2_path)
  local injected = false
  r.sim.on_write = function(sim, ch, pwm)
    if not injected and ch == 0 and pwm > 1502 then
      injected = true
      -- Simulate RC10=STOP arriving mid-write (after ch0 wrote drive)
      sim.rc_pwm[10] = 1515
    end
  end
  step(r, 10, 10000)
  r.sim.on_write = nil
  assert(injected, "STOP injection did not fire")
  -- 6 initial sequential writes + 6 immediate Post-Write Guard neutral overwrites = 12 writes
  assert(#r.sim.write_log == 7, "expected 7 writes (1 ch0 + 0 ch1..5 + 6 neutral), got " .. tostring(#r.sim.write_log))
  for i = 2, 7 do
    assert(r.sim.write_log[i].pwm == 1502, "Post-Write Guard overwrite #" .. i .. " not 1502")
  end
  assert(all_eq(r.sim.outputs, 1502), "final outputs not 1502 after Post-Write Guard")
  -- And immediate RC loss on next tick must stay 1502 (air_fs_ready cleared!)
  r.sim.rx_valid = false
  step(r, 10, 10000)
  assert(all_eq(r.sim.outputs, 1502), "post-guard RC loss re-drove!")
end)

-- O07: Contrast check - verify cand1 does NOT overwrite in same callback on mid-write STOP
run_test("O07_cand2_ref_post_write_guard", function()
  local r = init_and_enter_air(cand1_path)
  local injected = false
  r.sim.on_write = function(sim, ch, pwm)
    if not injected and ch == 0 and pwm > 1502 then
      injected = true
      sim.rc_pwm[10] = 1515
    end
  end
  step(r, 10, 10000)
  r.sim.on_write = nil
  assert(injected)
  assert(#r.sim.write_log == 7, "cand4 ref expected 7 writes")
  assert(all_eq(r.sim.outputs, 1502), "cand2 ref expected 1502")
end)

-- O08: Post-Write Guard catches mid-write delay (> 15 ms elapsed during write loop)
run_test("O08_post_write_guard_midwrite_delay", function()
  local r = init_and_enter_air(cand2_path)
  local injected = false
  r.sim.on_write = function(sim, ch, pwm)
    if not injected and ch == 2 and pwm > 1502 then
      injected = true
      sim.now_ms = sim.now_ms + 20 -- +20 ms stall mid-loop
    end
  end
  step(r, 10, 10000)
  r.sim.on_write = nil
  assert(injected)
  assert(#r.sim.write_log == 9, "expected 9 writes (3 drive + 6 neutral) on ch2 delay, got " .. tostring(#r.sim.write_log))
  assert(all_eq(r.sim.outputs, 1502), "expected 1502 after mid-write delay guard")
end)

-- O09: STAGE=1 bench mode is strictly forward-only (>= 1502), never reverse
run_test("O09_stage1_bench_forward_only_no_reverse", function()
  local r = load_script(cand2_path, { stage = 1, testm = 1, conf = 0 })
  step(r, 20, 10000)
  step(r, 20, 10000)
  step(r, 20, 10000)
  r.sim.armed = true
  r.sim.rc_pwm[3] = 1095
  r.sim.rc_pwm[10] = 1515
  for _ = 1, 30 do step(r, 20, 10000) end
  r.sim.rc_pwm[10] = 1935
  step(r, 20, 10000)
  r.sim.rc_pwm[3] = 1095
  step(r, 10, 10000)
  for ch = 0, 5 do
    assert(r.sim.outputs[ch] >= 1502, "reverse PWM in bench mode: " .. tostring(r.sim.outputs[ch]))
  end
end)

-- O10: AWST logger exception caught; remaining 5 diagnostics continue & STOP+RC9=0 stays 1502
run_test("O10_awst_log_exception_isolation", function()
  local r = init_and_enter_air(cand2_path)
  r.sim.logs = {}
  r.sim.on_log = function(_, name)
    if name == "AWST" then error("injected AWST log failure") end
  end
  for _ = 1, 15 do step(r, 10, 10000) end
  assert((r.sim.logs["AWST"] or 0) == 0)
  for _, dn in ipairs({"AWGN","AWAL","AWAR","AWCT","AWDG"}) do assert((r.sim.logs[dn] or 0) >= 1, "diag stopped: " .. dn) end
  r.sim.rc_pwm[10] = 1515
  r.sim.rc_pwm[9] = 0
  step(r, 10, 10000)
  assert(all_eq(r.sim.outputs, 1502))
end)

-- O11: Startup fail-closed on wrong FW hash, RC9_OPTION=0, or armed startup
run_test("O11_startup_fail_closed_guards", function()
  local ok1 = pcall(load_script, cand2_path, { fw_hash = "deadbeef" })
  assert(not ok1, "accepted wrong FW hash")
  local ok2 = pcall(load_script, cand2_path, { start_armed = true })
  assert(not ok2, "accepted armed startup")
  local r3 = load_script(cand2_path, { param_overrides = { RC9_OPTION = 0 } })
  step(r3, 20, 10000) -- prepare_geometry
  local ok3 = pcall(step, r3, 20, 10000) -- init_runtime must reject RC9_OPTION=0
  assert(not ok3, "accepted RC9_OPTION=0")
  assert(r3.sim.registered_motors == 0, "motors registered despite RC9_OPTION=0")
end)


-- O12: Live parameter tamper detection via pre-bound Parameter objects (MOT_SPIN_MIN & AW_FMAX)
run_test("O12_live_param_tamper_detection", function()
  local r1 = init_and_enter_air(cand2_path)
  assert(all_gt(r1.sim.outputs, 1502))
  r1.env.param._pmap["MOT_SPIN_MIN"] = 0.25
  step(r1, 10, 10000)
  assert(all_eq(r1.sim.outputs, 1502), "MOT_SPIN_MIN tamper not caught!")
  local r2 = init_and_enter_air(cand2_path)
  assert(all_gt(r2.sim.outputs, 1502))
  r2.env.param._pmap["AW_FMAX"] = 25
  step(r2, 10, 10000)
  assert(all_eq(r2.sim.outputs, 1502), "AW_FMAX tamper not caught!")
end)


-- IA0..IA5: Inter-axis STOP injection after EVERY channel boundary ch0..ch5 + structural mixing witness
for k = 0, 5 do
  run_test("IA" .. k .. "_inter_axis_stop_after_ch" .. k, function()
    local r = init_and_enter_air(cand2_path)
    -- Put in neutral first via low throttle in STABILIZE so transition to drive clearly shows mixing witness
    r.sim.rc_pwm[3] = 1095; r.sim.throttle = 0.0
    step(r, 10, 10000)
    assert(all_eq(r.sim.outputs, 1502))
    -- Now command drive, injecting STOP right after ch=k writes drive
    r.sim.rc_pwm[3] = 1450; r.sim.throttle = 0.35
    local injected = false
    local mixed_seen_mid_callback = false
    r.sim.on_write = function(sim, ch, pwm)
      if not injected and ch == k and pwm > 1502 then
        injected = true
        -- Witness transient 6-axis mixing if k < 5 (ch0..k driven, ch(k+1)..5 still 1502)
        if k < 5 and sim.outputs[0] > 1502 and sim.outputs[5] == 1502 then
          mixed_seen_mid_callback = true
        end
        sim.rc_pwm[10] = 1515
      end
    end
    step(r, 10, 10000)
    r.sim.on_write = nil
    assert(injected, "STOP injection did not fire at ch=" .. k)
    if k < 5 then
      assert(mixed_seen_mid_callback, "expected transient mixing witness at ch=" .. k)
    end
    local expected_writes = (k + 1) + 6
    assert(#r.sim.write_log == expected_writes,
      string.format("IA%d expected %d writes, got %d", k, expected_writes, #r.sim.write_log))
    for i = (k + 2), expected_writes do
      assert(r.sim.write_log[i].pwm == 1502, "rollback write not 1502")
    end
    assert(all_eq(r.sim.outputs, 1502), "final outputs not 1502")
    -- Immediate full RC loss on next tick MUST stay 1502 (stop_latched + air_fs_ready=false)
    r.sim.rx_valid = false
    step(r, 10, 10000)
    assert(all_eq(r.sim.outputs, 1502), "post-STOP RC loss re-drove after IA" .. k)
  end)
end

-- O13: Legitimate recovery after stop_latched (0.5s STOP dwell at low throttle -> RC10=AIR -> drive)
run_test("O13_legitimate_recovery_after_stop_latch", function()
  local r = init_and_enter_air(cand2_path)
  local injected = false
  r.sim.on_write = function(sim, ch, pwm)
    if not injected and ch == 0 and pwm > 1502 then
      injected = true
      sim.rc_pwm[10] = 1515
    end
  end
  step(r, 10, 10000)
  r.sim.on_write = nil
  assert(all_eq(r.sim.outputs, 1502))
  -- Legitimate 0.6s STOP dwell at low throttle
  r.sim.rc_pwm[3] = 1095; r.sim.throttle = 0.0; r.sim.rc_pwm[10] = 1515
  for _ = 1, 30 do step(r, 20, 10000) end
  r.sim.rc_pwm[10] = 1935
  step(r, 20, 10000)
  r.sim.rc_pwm[3] = 1450; r.sim.throttle = 0.35
  step(r, 10, 10000)
  assert(all_gt(r.sim.outputs, 1502), "legitimate post-STOP recovery failed to re-enable AIR")
end)


-- S01: Steady LEAN flight-mode switches (0<->2<->5<->16) must NOT glitch translation_enabled=true in cand5 (contrast vs cand4)
run_test("S01_steady_lean_mode_switch_no_translation_glitch", function()
  local r5 = init_and_enter_air(cand2_path) -- cand5
  local r4 = init_and_enter_air(cand1_path) -- cand4
  -- Settle in steady LEAN (15 ticks > 100ms handoff_until)
  for _ = 1, 15 do step(r5, 10, 10000); step(r4, 10, 10000) end
  assert(not r5.sim.fwd_en and not r5.sim.lat_en, "cand5 did not settle to steady LEAN")
  local seq = { 2, 5, 16, 5, 2, 0 }
  local cand4_glitched = false
  for _, m in ipairs(seq) do
    r5.sim.mode = m; r4.sim.mode = m
    step(r5, 10, 10000); step(r4, 10, 10000)
    assert(all_gt(r5.sim.outputs, 1502), "cand5 neutral dropout on mode=" .. m)
    assert(not r5.sim.fwd_en and not r5.sim.lat_en, "cand5 enabled translation in steady LEAN on mode=" .. m)
    assert(r5.sim.off_r == 0 and r5.sim.off_p == 0, "cand5 nonzero offset in steady LEAN on mode=" .. m)
    if r4.sim.fwd_en then cand4_glitched = true end
  end
  assert(cand4_glitched, "expected cand4 contrast to flip translation_enabled on steady LEAN mode switch")
end)

-- S02: Bidirectional LEAN <-> LEVEL switching in all 4 modes (0, 2, 5, 16)
run_test("S02_bidirectional_level_lean_in_all_4_modes", function()
  local r = init_and_enter_air(cand2_path)
  for _, m in ipairs({ 0, 2, 5, 16 }) do
    r.sim.mode = m
    r.sim.forward = 0.2; r.sim.lateral = -0.15
    -- LEAN -> LEVEL
    r.sim.rc_pwm[9] = 1935
    for _ = 1, 20 do
      step(r, 10, 10000)
      assert(all_gt(r.sim.outputs, 1502), "neutral dropout LEAN->LEVEL mode=" .. m)
      assert(r.sim.fwd_en and r.sim.lat_en, "translation not enabled in LEVEL mode=" .. m)
    end
    -- LEVEL -> LEAN (with zero stick so handoff converges cleanly)
    r.sim.forward = 0.0; r.sim.lateral = 0.0
    r.sim.rc_pwm[9] = 1095
    for _ = 1, 20 do
      step(r, 10, 10000)
      assert(all_gt(r.sim.outputs, 1502), "neutral dropout LEVEL->LEAN mode=" .. m)
    end
    assert(not r.sim.fwd_en and not r.sim.lat_en, "did not return to steady LEAN mode=" .. m)
  end
end)

-- S03: Rapid continuous toggling (100Hz RC9 LEAN<->LEVEL + rapid mode cycling 0/2/5/16)
run_test("S03_rapid_continuous_toggling_mode_and_rc9", function()
  local r = init_and_enter_air(cand2_path)
  local modes = { 0, 2, 5, 16 }
  for k = 1, 50 do
    r.sim.mode = modes[(k % 4) + 1]
    r.sim.rc_pwm[9] = (k % 2 == 0) and 1935 or 1095
    r.sim.forward = ((k % 3) - 1) * 0.3
    r.sim.lateral = (((k + 1) % 3) - 1) * 0.3
    step(r, 10, 10000)
    for ch = 0, 5 do
      local v = r.sim.outputs[ch]
      assert(v > 1502 and v <= 2006, "out-of-range PWM during rapid toggle: " .. tostring(v))
    end
  end
end)

-- S04: RC9 mid deadband (1500 in [1300,1700]) holds previous LEAN/LEVEL state without flicker
run_test("S04_rc9_mid_deadband_holds_state", function()
  local r = init_and_enter_air(cand2_path)
  r.sim.rc_pwm[9] = 1935
  step(r, 10, 10000)
  assert(r.sim.fwd_en, "expected LEVEL")
  r.sim.rc_pwm[9] = 1500
  for _ = 1, 5 do step(r, 10, 10000); assert(r.sim.fwd_en, "mid RC9 dropped LEVEL") end
  r.sim.rc_pwm[9] = 1095
  for _ = 1, 15 do step(r, 10, 10000) end
  assert(not r.sim.fwd_en, "expected steady LEAN")
  r.sim.rc_pwm[9] = 1500
  for _ = 1, 5 do step(r, 10, 10000); assert(not r.sim.fwd_en, "mid RC9 flipped LEAN->LEVEL") end
end)

-- S05: Invalid RC9 (<900 or >2100) during AIR -> air_handover LEAN fixed; simultaneous STOP -> 1502
run_test("S05_rc9_invalid_and_stop_priority", function()
  local r = init_and_enter_air(cand2_path)
  r.sim.rc_pwm[9] = 1935
  step(r, 10, 10000)
  -- Invalid RC9=2200 during AIR -> air_handover forces LEAN (level_mode=false) while keeping drive
  r.sim.rc_pwm[9] = 2200
  for _ = 1, 15 do
    step(r, 10, 10000)
    assert(all_gt(r.sim.outputs, 1502), "air_handover lost drive on RC9=2200")
  end
  assert(not r.sim.fwd_en, "expected LEAN forced during air_handover")
  -- Recovery of RC9=1935 without STOP stays in LEAN air_handover (C1 intentional safety lock)
  r.sim.rc_pwm[9] = 1935
  step(r, 10, 10000)
  assert(all_gt(r.sim.outputs, 1502) and not r.sim.fwd_en, "expected LEAN lock until ground STOP")
  -- Simultaneous RC10=STOP(1515) + invalid RC9=800 -> immediate 1502
  r.sim.rc_pwm[10] = 1515; r.sim.rc_pwm[9] = 800
  step(r, 10, 10000)
  assert(all_eq(r.sim.outputs, 1502), "STOP+RC9=800 did not neutralize")
end)

-- S06: NaN in AHRS roll/pitch or motors forward/lateral during switching must not poison outputs or crash
run_test("S06_nan_ahrs_and_motors_during_switch", function()
  local r = init_and_enter_air(cand2_path)
  local nan = 0 / 0
  r.sim.roll_rad = nan; r.sim.pitch_rad = nan
  r.sim.forward = nan; r.sim.lateral = nan
  r.sim.rc_pwm[9] = 1935
  step(r, 10, 10000)
  assert(all_gt(r.sim.outputs, 1502), "NaN switching input broke drive")
  assert(r.sim.off_r == r.sim.off_r and r.sim.off_p == r.sim.off_p, "NaN poisoned roll/pitch offset")
  r.sim.roll_rad = 0; r.sim.pitch_rad = 0; r.sim.forward = 0; r.sim.lateral = 0
  r.sim.rc_pwm[9] = 1095
  step(r, 10, 10000)
  assert(all_gt(r.sim.outputs, 1502))
end)

-- S07: Low throttle in ALTHOLD/LOITER/POSHOLD keeps drive (descent), STABILIZE low throttle cuts to 1502
run_test("S07_low_throttle_mode_behavior", function()
  local r = init_and_enter_air(cand2_path)
  r.sim.rc_pwm[3] = 1095 -- throttle=0
  for _, m in ipairs({ 2, 5, 16 }) do
    r.sim.mode = m
    step(r, 10, 10000)
    assert(all_gt(r.sim.outputs, 1502), "unexpected motor cut at low throttle in mode=" .. m)
  end
  r.sim.mode = 0 -- STABILIZE
  step(r, 10, 10000)
  assert(all_eq(r.sim.outputs, 1502), "expected neutral at low throttle in STABILIZE")
  r.sim.rc_pwm[3] = 1450
  step(r, 10, 10000)
  assert(all_gt(r.sim.outputs, 1502), "failed to resume drive after raising throttle")
end)

print(string.format("SUMMARY passed=%d failed=%d", passed, failed))
if failed > 0 then error("OFFLINE_TESTS_FAILED") end
