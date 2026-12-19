-- 読み取り専用のオフライン模擬試験。実機・SITL・通信機器には接続しない。
-- texlua tests/lua/test_v18.lua <対象Lua> <PR #2 の実ダンプ> [通常系の比較元Lua]
local file, dump, reference = arg[1], arg[2], arg[3]
assert(file and dump, "対象Luaと実ダンプを指定してください")
local base = {}
for line in io.lines(dump) do
  local k,v = line:match('^([^,]+),(.+)$')
  assert(k and not base[k], line)
  base[k] = assert(tonumber(v))
end
assert(base.AW_STAGE == 2 and base.AW_CONF == 47215 and base.AW_RLOG == 1)
local function zero() return 0 end
local function yes() return true end
local vec = {x=zero, y=zero, z=zero}
local function vector() return vec end
local function noop() end
-- 模擬 API 分を含む粗い上限検査。実際の FC の命令数や実時間とは異なる。
local function invoke(fn)
  local over = false
  debug.sethook(function() over = true end, '', base.SCR_VM_I_COUNT)
  local ok, a, b = pcall(fn)
  debug.sethook()
  assert(not over, '模擬実行の命令数超過')
  assert(ok, a)
  return a,b
end
local function rig(path)
  local s = {p={}, time=0, valid=true, pwm={[3]=1095,[9]=1935,[10]=1515},
    armed=false, lock=false, stop=false, spool=3, mode=0, t=.15, r=0, pch=0, y=0, f=0, l=0,
    adds=0, inits=0, writes=0, logs={}, last={}, fail={}, messages={}}
  for k,v in pairs(base) do s.p[k]=v end
  local function write() s.writes=s.writes+1 end
  local env = {
    assert=assert, type=type, pcall=pcall, pairs=pairs, ipairs=ipairs, math=math, string=string,
    FWVersion={major=function() return 4 end, minor=function() return 7 end,
      patch=function() return 2 end, hash=function() return 'fb773567' end},
    arming={is_armed=function() return s.armed end, get_aux_auth_id=zero,
      set_aux_auth_failed=function() s.auth=false end, set_aux_auth_passed=function() s.auth=true end},
    param={get=function(_,k) return s.p[k] end, add_table=yes,
      add_param=function(_,_,_,k) assert(s.p['AW_'..k]); return true end},
    Parameter=function() return {
      init=function(self,k) self.key=k; return true end,
      get=function(self)
        if s.fail.read and self.key=='AW_RLOG' then error('模擬読取例外') end
        return s.p[self.key]
      end} end,
    millis=function() return {tofloat=function() return s.time end} end,
    rc={get_pwm=function(_,ch) return s.pwm[ch] end, has_valid_input=function() return s.valid end,
      get_channel=function() return {norm_input_dz=zero} end},
    vehicle={get_mode=function() return s.mode end},
    SRV_Channels={set_output_scaled=write, get_emergency_stop=function() return s.stop end,
      set_output_pwm_chan_timeout=function(_,ch,pwm,ms)
        assert(ms==60 and ch>=0 and ch<=5 and not s.out[ch+1])
        s.out[ch+1]=pwm
      end},
    Motors_6DoF={add_motor=function() s.adds=s.adds+1 end, init=function(_,n)
      assert(n==6 and s.adds==6); s.inits=s.inits+1; return true end},
    attitude_control={set_offset_roll_pitch=write, set_forward_enable=noop, set_lateral_enable=noop},
    ahrs={get_gyro=vector, get_velocity_NED=vector, healthy=yes, get_roll_rad=zero, get_pitch_rad=zero,
      get_yaw_rad=zero, get_EAS2TAS=function() return 1 end},
    motors={get_throttle=function() return s.t end, get_spool_state=function() return s.spool end,
      get_interlock=function() return s.lock end, set_frame_string=noop, set_external_limits=noop,
      get_forward=function() return s.f end, get_lateral=function() return s.l end,
      get_roll=function() return s.r end, get_pitch=function() return s.pch end, get_yaw=function() return s.y end,
      get_roll_ff=zero, get_pitch_ff=zero, get_yaw_ff=zero},
    logger={write=function(_,k,_,fmt,...)
      assert(#fmt==select('#',...))
      s.logs[k]=(s.logs[k] or 0)+1
      if s.fail[k] then error('模擬ログ例外 '..k) end
      s.last[k]={...}
    end},
    gcs={send_text=function(_,_,msg)
      if s.fail.gcs then error('模擬通知例外') end
      s.messages[msg]=true
    end}
  }
  function s:init()
    local start = invoke(assert(loadfile(path or file,'t',env)))
    self.cb,self.delay=invoke(start)
    if self.inits==0 then
      assert(not self.auth and self.adds==0 and self.writes==0)
      self.cb,self.delay=invoke(self.cb)
    end
    assert(self.inits==1)
  end
  function s:step(count,ms)
    for _=1,count or 1 do
      self.out={}
      self.time=self.time+(ms or self.delay)
      self.cb,self.delay=invoke(self.cb)
      assert(self.delay==10 or self.delay==20)
      if self.no_route then
        assert(next(self.out)==nil and not self.auth,'誤配線のまま出力更新')
        return self
      end
      for i=1,6 do
        local x=self.out[i]
        assert(x and x>=1006 and x<=2006 and x%1==0,'出力欠落・範囲外')
      end
    end
    return self
  end
  function s:neutral()
    for i=1,6 do assert(self.out[i]==1502,'中立逸脱 '..table.concat(self.out,',')) end
  end
  function s:air()
    for i=1,6 do assert(self.out[i]>1502,'AIR推力なし '..table.concat(self.out,',')) end
  end
  function s:qualify(position)
    self.pwm[10]=1515
    self.pwm[3]=position==1095 and 1515 or 1095
    self:step(30)
    self.pwm[10]=position or 1935
    self:step()
  end
  return s
end
local function start(path)
  local s=rig(path)
  s:init()
  s:step():neutral()
  assert(s.auth)
  s.armed,s.lock=true,true
  return s
end
local function flying(path)
  local s=start(path)
  s:qualify()
  s:neutral()
  s.pwm[3]=1400
  s:step(15):air()
  return s
end
-- 現行の遅延応答の観測。値の良否は飛行状態と実波形を含めて別に判断する。
local function timing_probe()
  for _,ms in ipairs({60, 80, 100, 101, 173}) do
    local s=flying()
    s:step(1,ms)
    local first=table.concat(s.out,',')
    s:step()
    print('更新間隔(ms)',ms,'復帰時',first,'次周期',table.concat(s.out,','))
  end
end
local n, failures=0,0
local function test(name,f)
  n=n+1
  local ok,why=pcall(f)
  if not ok then failures=failures+1; print('FAIL',name,why) end
end
for k,v in pairs({RC9_OPTION=0, RC11_OPTION=301, SERVO7_FUNCTION=94, SERVO8_FUNCTION=33,
  SERVO1_MIN=1100, SERVO2_MAX=2100, SERVO3_REVERSED=1, SERVO14_MIN=1200, SERVO14_REVERSED=1,
  SERVO6_TRIM=1499, AW_DB5=60, MOT_SPIN_MIN=1, MOT_THST_EXPO=2, MOT_THST_HOVER=0,
  MOT_BAT_CURR_MAX=20, RCMAP_THROTTLE=9}) do
  test('不正設定 '..k,function()
    local s=rig()
    s.p[k]=v
    local ok=pcall(s.init,s)
    assert(not ok and s.adds==0 and s.inits==0 and s.writes==0 and not s.auth,'初期化または書込に到達')
  end)
end
test('起動後に配線設定が変更された',function()
  local s=rig(); s:init(); s:step()
  s.p.SERVO6_FUNCTION=95
  s.no_route=true
  s:step()
  s.p.SERVO6_FUNCTION=99
  s:step()
end)
test('段階2と単発試験の競合',function()
  local s=rig(); s.p.AW_TESTM=1; s:init(); s:step():neutral(); assert(not s.auth)
end)
test('初期未設定',function()
  local s=rig(); s.p.AW_STAGE=0; s:init(); s:step(50):neutral(); assert(not s.auth)
end)
test('STOP滞留時間未満',function()
  local s=start(); s:step(24); s.pwm[10]=1935; s:step()
  s.pwm[3]=1400; s:step():neutral()
end)
test('AIRからWATER直行直後の全受信断',function()
  local s=flying()
  s.pwm[10]=1095; s:step():neutral()
  s.valid=false; s:step():neutral()
  s.valid=true; s.pwm[10]=1935; s:step():neutral()
  s:qualify(); s.pwm[3]=1400; s:step():air()
end)
for _,ch in ipairs({9,3}) do
  for _,pos in ipairs({1095,1515}) do
    test('RC'..ch..'異常時のRC10='..pos,function()
      local s=flying()
      s.pwm[ch]=0; s.pwm[10]=pos; s:step():neutral()
      s.valid=false; s:step():neutral()
    end)
  end
end
test('停止中の事前許可だけでは退避しない',function()
  local s=start(); s:qualify(); s:neutral()
  s.valid=false; s:step():neutral()
end)
test('AIR出力後の低スロットルを着地と誤認しない',function()
  local s=flying()
  s.pwm[3]=1095; s:step():neutral()
  s.valid=false; s.mode=9; s:step():air()
  s.spool=1; s:step():neutral()
  s.spool=3; s:step():air()
  s.valid=true; s.pwm[10]=1515; s:step():neutral()
  s.valid=false; s:step():neutral()
end)
test('RC9だけの異常で低スロットル抑止を迂回しない',function()
  local s=flying()
  s.pwm[3]=1095; s.pwm[9]=nil; s:step():neutral()
end)
test('AIR出力中の受信断で古いSTOPを無視し退避継続',function()
  local s=flying()
  s.valid=false; s.pwm[10]=1515; s.mode=9
  s:step(15):air()
  assert(s.last.AWDG[4]==1 and s.last.AWRT[3]==0)
  s.valid=true; s.pwm[10]=1935; s:step():air()
  s.pwm[10]=1515; s:step():neutral()
end)
for _,key in ipairs({'armed','lock','stop'}) do
  test('禁止期間中の再許可 '..key,function()
    local s=flying()
    s[key]=not s[key]; s:step():neutral()
    s:qualify(); s.pwm[3]=1400; s:step():neutral()
    s[key]=not s[key]; s:step():neutral()
    s:qualify(); s.pwm[3]=1400; s:step():air()
  end)
end
test('RC9即時切替',function()
  local s=flying()
  for _,p in ipairs({1095,1935,1095}) do
    s.pwm[9]=p; s:step():air()
    assert(s.last.AWRT[3]==(p==1935 and 1 or 0))
  end
end)
test('WATER受信断',function()
  local s=start(); s:qualify(1095)
  s.pwm[3]=1095; s:step(); assert(s.out[1]<1502)
  s.valid=false; s:step():neutral()
  s.valid=true; s:step():neutral()
end)
local labels={'AWRT','AWST','AWGN','AWAL','AWAR','AWCT','AWDG'}
for _,label in ipairs(labels) do
  test('個別ログの隔離 '..label,function()
    local s=flying(); s.fail[label]=true
    local before={}
    for _,k in ipairs(labels) do before[k]=assert(s.logs[k]) end
    s:step(40):air()
    for _,k in ipairs(labels) do
      local delta=s.logs[k]-before[k]
      assert(k==label and delta==1 or k~=label and delta>=3,'記録停止・再試行 '..k)
    end
  end)
end
test('全ログと通知同時例外',function()
  local s=flying()
  for _,k in ipairs(labels) do s.fail[k]=true end
  s.fail.gcs=true; s:step(40):air()
  s.pwm[10]=1515; s:step():neutral()
end)
test('ログ設定読取例外',function()
  local s=flying(); s.fail.read=true; s:step(50):air()
end)
test('飽和・複合入力・比較元と全出力一致',function()
  local s=flying()
  local other=reference and flying(reference)
  local minimum,maximum,scaled=2006,1006,0
  for i=1,1200 do
    local function sample(a)
      a.pwm[9]=i%80<40 and 1935 or 1095
      a.r,a.pch,a.y=math.sin(i*.07),math.cos(i*.03),math.sin(i*.04)
      a.f,a.l,a.t=math.sin(i*.1),math.cos(i*.1),(i%101)/100
      a:step():air()
    end
    sample(s)
    if other then sample(other) end
    for j=1,6 do
      if other then assert(s.out[j]==other.out[j],'比較元と差異 '..i..'/'..j) end
      minimum,maximum=math.min(minimum,s.out[j]),math.max(maximum,s.out[j])
    end
    if s.last.AWAL[3]<.999 then scaled=scaled+1 end
  end
  assert(scaled>0)
  print('AIR 1200周期 PWM最小/最大',minimum,maximum,'比較元',reference or 'なし')
end)
timing_probe()
print('試験数',n,'成功',n-failures,'失敗',failures)
if failures>0 then os.exit(1) end
