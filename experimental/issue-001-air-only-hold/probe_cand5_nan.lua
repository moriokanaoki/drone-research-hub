-- Non-destructive behavioral probe of cand5 (unmodified) under single/persistent/recovering NaN inputs
-- across steady LEAN, steady LEVEL, and LEAN<->LEVEL handoff.
local function out_line(s) io.write(tostring(s) .. "\n"); io.flush() end
if not _G.print then _G.print = out_line end

local cand5_path = assert(arg[1])
local param_path = assert(arg[2])

local base_params = {}
do
  local f = assert(io.open(param_path, "r"))
  for line in f:lines() do
    local k, v = line:match("^([A-Za-z0-9_]+)[,%s]+([%-0-9%.eE]+)")
    if k and v then base_params[k] = tonumber(v) end
  end
  f:close()
end

local f = assert(io.open(cand5_path, "r"))
local cand5_src = f:read("*a")
f:close()

local function make_u32(v) return { _v=v, tofloat=function(s) return s._v+0.0 end } end
local function make_vec3(x,y,z) return { x=function() return x end, y=function() return y end, z=function() return z end } end

local function boot_in_air()
  local pmap = {}
  for k,v in pairs(base_params) do pmap[k]=v end
  pmap.AW_STAGE=2; pmap.AW_CONF=47215; pmap.AW_TESTM=0; pmap.AW_RLOG=1
  local sim = {
    now_ms=1000, armed=false, interlock=true, estop=false, mode=5, spool=3, rx_valid=true,
    rc_pwm={[1]=1500,[2]=1500,[3]=1095,[4]=1500,[9]=1095,[10]=1515},
    roll=0, pitch=0, yaw=0, roll_ff=0, pitch_ff=0, yaw_ff=0, throttle=0.35,
    forward=0.3, lateral=0.2, hover=0.45, roll_rad=math.rad(15), pitch_rad=math.rad(-10),
    gyro=make_vec3(0,0,0), eas2tas=1.0, ahrs_healthy=true,
    outputs={[0]=0,[1]=0,[2]=0,[3]=0,[4]=0,[5]=0}, notes={}, faults={},
    off_r=0, off_p=0, fwd_en=false, lat_en=false,
  }
  local env = {}
  for k,v in pairs(_G) do env[k]=v end
  env.FWVersion = { major=function() return 4 end, minor=function() return 7 end, patch=function() return 2 end, hash=function() return "fb773567896014da" end }
  env.millis = function() return make_u32(sim.now_ms) end
  env.arming = { is_armed=function() return sim.armed end, get_aux_auth_id=function() return 1 end, set_aux_auth_failed=function() end, set_aux_auth_passed=function() end }
  env.param = { get=function(_,n) return pmap[n] end, add_table=function() return true end, add_param=function(_,_,_,n,d) if pmap["AW_"..n]==nil then pmap["AW_"..n]=d end return true end }
  env.Parameter = function() local b; return { init=function(_,n) b=n; return pmap[n]~=nil end, get=function() return pmap[b] end } end
  env.motors = {
    add_motor=function() end, init=function() return true end, set_external_limits=function() end, set_frame_string=function() end,
    get_interlock=function() return sim.interlock end, get_spool_state=function() return sim.spool end,
    get_throttle=function() return sim.throttle end, get_throttle_hover=function() return sim.hover end,
    get_roll=function() return sim.roll end, get_pitch=function() return sim.pitch end, get_yaw=function() return sim.yaw end,
    get_roll_ff=function() return sim.roll_ff end, get_pitch_ff=function() return sim.pitch_ff end, get_yaw_ff=function() return sim.yaw_ff end,
    get_forward=function() return sim.forward end, get_lateral=function() return sim.lateral end,
  }
  env.Motors_6DoF = env.motors
  env.rc = { has_valid_input=function() return sim.rx_valid end, get_pwm=function(_,c) return sim.rc_pwm[c] end, get_channel=function() return { norm_input_dz=function() return 0 end } end }
  env.SRV_Channels = { get_emergency_stop=function() return sim.estop end, set_output_scaled=function() end, set_output_pwm_chan_timeout=function(_,c,p) sim.outputs[c]=p end }
  env.ahrs = { get_roll_rad=function() return sim.roll_rad end, get_pitch_rad=function() return sim.pitch_rad end, get_gyro=function() return sim.gyro end, get_EAS2TAS=function() return sim.eas2tas end, healthy=function() return sim.ahrs_healthy end, get_velocity_NED=function() return make_vec3(0,0,0) end }
  env.vehicle = { get_mode=function() return sim.mode end }
  env.attitude_control = { set_forward_enable=function(_,v) sim.fwd_en=v end, set_lateral_enable=function(_,v) sim.lat_en=v end, set_offset_roll_pitch=function(_,r,p) sim.off_r=r; sim.off_p=p end }
  env.gcs = { send_text=function(_,s,t) sim.notes[#sim.notes+1]=t end }
  env.logger = { write=function(_,n,_,_,_,rsn) if n=="AWDG" then sim.faults[#sim.faults+1]=rsn end end }

  local chunk = assert(load(cand5_src, "@cand5", "t", env))
  local fn = chunk()
  local function tick(dt)
    sim.now_ms = sim.now_ms + (dt or 10)
    local ok, nfn = pcall(fn)
    if not ok then return false, tostring(nfn) end
    fn = nfn
    return true, nil
  end
  assert(tick(20)); assert(tick(20)); assert(tick(20))
  sim.armed = true
  for _=1,30 do assert(tick(20)) end
  sim.rc_pwm[10]=1935; assert(tick(20))
  sim.rc_pwm[3]=1450
  for _=1,20 do assert(tick(10)) end
  sim.notes = {}; sim.faults = {}
  return sim, tick
end

local nan = 0 / 0

-- Case 1: Single AHRS roll=NaN in steady LEAN (aircraft actually at 15 deg), then switch LEAN->LEVEL
do
  local sim, tick = boot_in_air()
  sim.roll_rad = nan
  local ok1 = tick(10)
  -- Switch LEAN -> LEVEL while roll_rad still NaN
  sim.rc_pwm[9] = 1935
  local ok2 = tick(10)
  -- Notice off_r started from 0 instead of 15 deg!
  print(string.format("C1_ahrs_roll_nan_lean_to_level: ok=%s/%s off_r=%.3f (expected_real_start~15) pwm0=%d notes=%d faults=%s",
    tostring(ok1), tostring(ok2), sim.off_r, sim.outputs[0], #sim.notes, tostring(sim.faults[#sim.faults])))
end

-- Case 2: Persistent motors.forward=NaN in steady LEVEL (20 ticks) -> silent loss of XY thrust, then recover
do
  local sim, tick = boot_in_air()
  sim.rc_pwm[9] = 1935
  for _=1,20 do assert(tick(10)) end
  local pwm_before = {sim.outputs[0], sim.outputs[1], sim.outputs[2], sim.outputs[3], sim.outputs[4], sim.outputs[5]}
  sim.forward = nan
  for _=1,20 do assert(tick(10)) end
  local pwm_during = {sim.outputs[0], sim.outputs[1], sim.outputs[2], sim.outputs[3], sim.outputs[4], sim.outputs[5]}
  sim.forward = 0.3
  for _=1,20 do assert(tick(10)) end
  local pwm_after = {sim.outputs[0], sim.outputs[1], sim.outputs[2], sim.outputs[3], sim.outputs[4], sim.outputs[5]}
  print(string.format("C2_motors_fwd_nan_level_20ticks: before_p0..2=%d,%d,%d during_p0..2=%d,%d,%d after_p0..2=%d,%d,%d notes=%d last_fault=%s",
    pwm_before[1],pwm_before[2],pwm_before[3], pwm_during[1],pwm_during[2],pwm_during[3], pwm_after[1],pwm_after[2],pwm_after[3], #sim.notes, tostring(sim.faults[#sim.faults])))
end

-- Case 3: Persistent motors.forward=NaN during LEVEL->LEAN handoff (20 ticks)
do
  local sim, tick = boot_in_air()
  sim.rc_pwm[9] = 1935
  for _=1,20 do assert(tick(10)) end
  sim.forward = nan
  sim.rc_pwm[9] = 1095
  for _=1,15 do assert(tick(10)) end
  print(string.format("C3_motors_fwd_nan_level_to_lean: off_r=%.3f off_p=%.3f fwd_en=%s pwm0=%d notes=%d",
    sim.off_r, sim.off_p, tostring(sim.fwd_en), sim.outputs[0], #sim.notes))
end

-- Case 4: Single motors.roll=NaN -> script CRASHES (assert AIR nonfinite allocation) -> 60ms timeout thrust loss!
do
  local sim, tick = boot_in_air()
  sim.roll = nan
  local ok, err = tick(10)
  print(string.format("C4_motors_roll_nan: ok=%s err=%s", tostring(ok), tostring(err)))
end

-- Case 5: ahrs:healthy() == false in AIR -> cand5 ignores it completely!
do
  local sim, tick = boot_in_air()
  sim.ahrs_healthy = false
  for _=1,15 do assert(tick(10)) end
  print(string.format("C5_ahrs_unhealthy_in_air: pwm0=%d notes=%d last_fault=%s", sim.outputs[0], #sim.notes, tostring(sim.faults[#sim.faults])))
end
