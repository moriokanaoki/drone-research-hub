# 15度ティルトHexa オーバーシュート低減調整メモ

対象ログ:

```text
C:\Users\naoki\OneDrive\ドキュメント\Mission Planner\logs\HEXAROTOR\1\2026-06-28 21-09-39.bin
```

解析結果:

```text
最大WP経路逸脱: 3.08 m
平均WP経路逸脱: 0.94 m
最大ロール/ピッチ: 0.61 deg
開始-終了位置ずれ: 2.13 m
```

## 考察

最大ロール/ピッチが0.61 deg程度であるため，機体が大きく傾いて暴れているわけではない。

一方で，WP経路から最大3 m以上外側へ膨らんでいるため，主原因は姿勢不安定ではなく，水平移動時の減速・制動不足と考えられる。

15度ティルトHexaでは，機体を傾けずに水平推力成分で移動するため，ノーマルHexaのような機体傾斜による強い加減速とは応答が異なる。そのため，短い10 m四方のAUTOミッションでは，速度・加速度設定が高いと角で止まりきれず，外側へオーバーシュートしやすい。

## 調整内容

対象:

```bash
/home/nokimo/lab_hexa_env_463/params/tilt15_hexa_mission_planner.parm
/home/nokimo/ardupilot-Copter-4.6.3/Tools/autotest/default_params/gazebo-hexa-x-tilt15-lua-mission-planner.parm
/home/nokimo/ardupilot-Copter-4.6.3/lua_profiles/tilt15_hexa_tuned_square10m/tilt15_hexa_tuned_square10m.lua
```

変更1: 水平推力ゲインを低減

```lua
local HGAIN = 5.0
```

から

```lua
local HGAIN = 3.0
```

へ変更した。

理由:

Luaミキサ側の水平推力成分が強すぎると，WP到達前後の制御入力に対して機体が進みすぎ，角で大きく膨らむ可能性があるため。

変更2: AUTOミッション速度を低下

```text
WPNAV_SPEED 200
```

から

```text
WPNAV_SPEED 100
```

へ変更した。

理由:

10 m四方の短い区間では2 m/sだと減速距離が不足しやすいため，1 m/sに落として角での制動余裕を増やす。

変更3: WP加速度・旋回加速度を低下

```text
WPNAV_ACCEL 40
WPNAV_ACCEL_C 25
```

理由:

急な加減速や角の通過時の膨らみを抑えるため。

変更4: WP半径を縮小

```text
WPNAV_RADIUS 50
```

理由:

以前の1.5 mではWP到達判定が広く，角を手前で通過した扱いになりやすい。0.5 mへ下げ，より角に近い位置を通るようにした。

変更5: 水平位置制御ゲインを減衰寄りへ変更

```text
PSC_NE_POS_P 0.40
PSC_NE_VEL_P 0.55
PSC_NE_VEL_I 0.06
PSC_NE_VEL_D 0.06
PSC_NE_VEL_IMAX 0.25
PSC_NE_VEL_FF 0.00
```

理由:

水平推力による移動では応答遅れが出やすいため，位置・速度PとIを抑え，D成分をやや増やして振動と行き過ぎを抑える。

## 次の確認

同じ10 m四方3周ミッションを再実行し，以下を比較する。

```text
最大WP経路逸脱
平均WP経路逸脱
開始-終了位置ずれ
軌跡の角部の膨らみ
最大ロール/ピッチ
```

目標:

```text
最大WP経路逸脱: 1.0 m以下
平均WP経路逸脱: 0.5 m以下
最大ロール/ピッチ: 1 deg以下
```

