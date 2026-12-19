"""Build the self-contained Japanese report and the simulation/evidence archive."""
import base64
import hashlib
import json
import shutil
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

work = Path(__file__).resolve().parent
root = work/'gazebo_validation'
out = work.parent/'outputs'
results = root/'results'
analysis = results/'analysis'
sys.path.insert(0,str(root))
from review_runs import review

runs = {
    'fixed_default': ('固定ブイ・水平移動あり',3.0),
    'drifting_default': ('漂流ブイ・水平移動あり',3.0),
    'vertical_default': ('漂流ブイ・鉛直移動のみ',3.0),
    'fixed_ekf3': ('固定ブイ・水平移動あり',1.4),
    'drifting_ekf3': ('漂流ブイ・水平移動あり',1.4),
    'vertical_ekf3': ('漂流ブイ・鉛直移動のみ（初回）',1.4),
    'vertical_repeat': ('漂流ブイ・鉛直移動のみ（再試行）',1.4),
}
records = {k:review(results/k) for k in runs}
for k,item in records.items():
    f=results/k
    assert (f/'receiver_audit.json').is_file() and (f/'logs/00000001.BIN').stat().st_size>100000
    if (f/'metrics.json').exists():
        assert item['passed']==9,k
    else:
        assert item['passed']<9,k
(analysis/'window_review.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
shutil.copyfile(work/'flight_receiver_parameters.json',analysis/'flight_receiver_parameters.json')
def table(headers,rows):
    cells=''.join('<th scope="col">'+h+'</th>' for h in headers)
    body=''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in row)+'</tr>' for row in rows)
    return f'<div class="scroll"><table><thead><tr>{cells}</tr></thead><tbody>{body}</tbody></table></div>'
table1=table(['ブイと機体の条件','ソナー期限','区間合格','有効GPS1の<br>最大水平差','AIR復帰後の<br>FC最大水平差'],[
    [runs[k][0],f'{runs[k][1]:.1f} 秒',f"{r['passed']} / 9",f"{1000*r['max_valid_gps_m']:.1f} mm",
     f"{r['return_global_m']:.3f} m"] for k,r in records.items()])
table2=table(['配布版の設定（3秒）','ソナー停止から<br>測位無効まで','ソナー再開から<br>有効まで','モード通知断から<br>測位無効まで','通知再開から<br>有効まで'],[
    [runs[k][0]]+[f'{records[k][v]:.2f} 秒' for v in ('sonar_stop_s','sonar_recovery_s','mode_stop_s','mode_recovery_s')]
    for k in list(runs)[:3]])
defaults=[records[k] for k in list(runs)[:3]]
short=records['vertical_ekf3']
short_times='、'.join(f'{v:.2f}' for v in short['steady_water_nofix_gga'])
default_invalid=[f"{runs[k][0]}（{', '.join(str(t) for t in records[k]['steady_water_nofix_gga'])} 秒）" for k in list(runs)[:3] if records[k]['steady_water_nofix_gga']]
steady_note=('既定3秒で同じ区間に測位無効GGAが出た条件は'+'、'.join(default_invalid)+'。' if default_invalid
             else '既定3秒の3試行では、この区間に測位無効のGGAを認めなかった。')
graph=analysis/'default_plot'/'position_comparison.png'
default_motion=json.loads((graph.parent/'summary.json').read_text())
chart=base64.b64encode(graph.read_bytes()).decode()
text=f'''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>単一GPS入力の統合検証 | Gazebo・ArduCopter SITL</title>
<style>
*{{box-sizing:border-box}}body{{max-width:990px;margin:0 auto;padding:30px clamp(16px,4vw,46px) 65px;color:#14242d;font:16px/1.7 system-ui,"Yu Gothic",sans-serif;background:white}}h1{{font-size:clamp(27px,5vw,40px);line-height:1.25;margin:10px 0 16px}}h2{{margin:35px 0 10px;font-size:23px;color:#153c48}}p{{margin:8px 0 14px}}.lead{{border-left:4px solid #216a78;padding:8px 16px;background:#f0f7f7}}.scroll{{overflow-x:auto;margin:12px 0}}table{{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}}th,td{{padding:8px 10px;border-bottom:1px solid #cfdadf;text-align:right;white-space:nowrap}}th{{background:#edf3f5}}td:first-child,th:first-child{{text-align:left}}img{{display:block;width:100%;height:auto}}figure{{margin:12px 0}}figcaption,.detail{{font-size:14px;color:#415460}}code{{font:0.93em Consolas,monospace}}@media print{{body{{max-width:none;padding:0;font-size:11pt}}table,figure{{break-inside:avoid}}h2{{break-after:avoid}}}}
</style><main>
<header><p>2026年11月25日　｜　Gazebo Sim 8.14.0・ArduCopter SITL 4.7.2</p><h1>空中・水中の測位を同じGPS1へ送る統合試験</h1>
<p class="lead">配布版のソナー有効期限3秒で、固定ブイ、漂流ブイ、同じ水平位置で潜水・浮上する対照の3条件を実行した。成立した空水モード、GPS1の測位状態、機体真値との水平差に対する9区間の判定は、合計 <strong>{sum(r['passed'] for r in defaults)} / 27</strong>。水平位置を約13 m急変させた試験では、GPS1の座標が戻った後にもフラコンの推定位置が約12 mずれた。</p></header>
<h2>どの信号を通したか</h2>
<p>模擬プロポのRC10をS.BUSで上側・下側ラズパイの中継ソフトに通し、フラコンのB版v18 LuaがAIR／WATERの成立を判定した。Luaが返す <code>AW_GPS_SRC</code> を上下2個のMAVProxyで上側に戻し、上側が座標を選択した。下側からフラコンへは、両モードとも同じNMEA用UARTでGGA/RMCを送った。</p>
<p>AIRでは機体と一緒に動くブイアンテナの生GPSを使う。WATERではブイと機体を分け、ブイGPSにソナーの斜距離・方位・仰角から求めた水平変位を加える。水深はこのGPS入力の検証対象に含めていない。DataFlashでGPS1のNMEA検出、GPS2無効、SITL内蔵GPS無効、EKF3の選択とGPSの使用を照合した。</p>
<h2>区間別の結果</h2>{table1}
<p class="detail">各試行で、①ソナー未接続のAIR、②直接WATER操作を拒否してAIRを維持、③水中A、④水中B相当、⑤ソナー途絶、⑥ソナー復帰、⑦AIR復帰、⑧AIR中のモード通知途絶、⑨通知復帰を評価。鉛直対照の③④は同じ水平位置。各区間は、成立モードと水没状態を照合し、測位無効が必要な区間はfix_type=1、正常区間はfix_type=3かつ全GPS1サンプルの水平差が0.25 m未満を合格とした。フラコン推定位置は別に評価した。</p>
<p>表のGPS1欄は評価区間の有効測位だけの値で、切替の瞬間や欠測中を含まない。FC欄は、試験開始68～71.5秒の <code>GLOBAL_POSITION_INT</code> とGazebo機体真値の最大水平差。水中BからAIRへ戻すとき、水平位置を約13.15 m変えた条件と、水平位置を一定にして高さのみ変えた条件で差が表れた。固定ブイの既定値試行ではフラコンが <code>GPS Glitch or Compass error</code> を記録した。</p>
<p>水中AからBへ水平に4.47 m移したとき、Bを最初に観測してからGPS1の有効な水平座標が真値の0.25 m以内に収まり続けるまで、固定ブイで{default_motion['fixed']['gps_settle_after_station_B_sample_s']:.2f}秒、漂流ブイで{default_motion['drifting']['gps_settle_after_station_B_sample_s']:.2f}秒かかった。1 Hz入力と、水中モードで有効にした座標の平滑化を含む時間。</p>
<figure><img src="data:image/png;base64,{chart}" alt="漂流ブイ条件での東・北座標とGPS1の測位状態。機体真値、生GPS、GPS1、FC推定位置の比較"><figcaption>配布版の既定値を使った漂流ブイ試行。黒はGazeboの機体位置、黄土色はブイ、青は有効なGPS1、紫はフラコンの推定位置。横軸は実時間。</figcaption></figure>
<h2>欠測と切替直後の挙動</h2>{table2}
<p>46～51秒はソナー入力、72～78秒はフラコンから上側へのモード通知を含むテレメトリを止めた。水中でソナーが失効したときとモードが未確定になったときは、GPS1が「測位なし」になった。表は遮断／再開の指令からフラコンで最初に対応するfix_typeを読んだ実時間。ソナー有効期限は最後の受信から数えるので、遮断指令からの秒数とは起点が異なる。</p>
<p>1.4秒に短縮した鉛直対照の初回は、水中でソナーを送っていた26～46秒と54～59秒にも、{short_times} 秒で測位無効のGGAを記録した。2つの評価区間が不合格になり、同条件の再試行は9区間とも合格した。{steady_note} 初回の欠測原因は記録だけでは特定できない。</p>
<p>漂流ブイ試行では、ブイの位置を瞬時に切り離した22秒のサンプルで、上側がWATER成立を反映する前に、機体から約6 m離れたブイの生座標を1回送った。既定3秒の試行では22.01秒に生座標のGGA、22.06秒に測位無効、24.01秒に合成座標を確認した。1.4秒の試行でも同じ順序だった。ブイの分離からモード成立反映までのずれは、静定区間の精度だけでは捉えられない。</p>
<h2>試験の範囲と再現資料</h2>
<p>7 kg・ローター傾斜15度の6ローター機体モデル、岸、水面、浮力・抵抗、水底をGazeboで動かした。固定ブイは水面の東3 m・北0 m。漂流ブイは東へ0.12 m/sで移動し、北方向は振幅0.9 mで変化する。ソナー観測を1 Hzで真値から生成し、水中A・Bは約3.96 mの深さに静定した。試験は非アームで実行し、機体をGazeboの位置指定機能で移動した。空中区間は乾いた支持面上である。実飛行、自力潜航、位置保持制御、音響の反射・雑音、実機配線・無線の品質は未検証。</p>
<p>ZIP内の「再現手順.txt」から同じ環境で再実行できる。各試行の <code>sensor_truth.csv</code> と <code>fluid_truth.csv</code> に真値、<code>observations.json</code> にNMEAと受信テレメトリ、<code>logs/00000001.BIN</code> にフラコンの記録を収録した。<code>results/analysis/window_review.json</code> に不合格を含む全7試行・63区間の事後集計がある。</p>
</main></html>'''
report=out/'Gazebo_SITL_単一GPS統合_検証結果.html'
report.write_text(text,encoding='utf-8')
archive=out/'Gazebo_SITL_単一GPS統合_再現環境と試験ログ.zip'
files={p.relative_to(root).as_posix():p for p in root.iterdir() if p.is_file()}
for p in (root/'assets').rglob('*'):
    if p.is_file(): files[p.relative_to(root).as_posix()]=p
for p in analysis.rglob('*'):
    if p.is_file(): files[p.relative_to(root).as_posix()]=p
for k in runs:
    for n in ('metrics.json','fluid_truth.csv','sensor_truth.csv','observations.json','trial_settings.json','sitl.parm',
              'shore_water.sdf','models/shore_hexa_tilt15/model.sdf','gazebo.log','copter.log','buoy.log','aircraft.log',
              'logs/00000001.BIN','receiver_audit.json'):
        p=results/k/n
        if p.is_file(): files[p.relative_to(root).as_posix()]=p
files['検証結果.html']=report
hashes={k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in files.items()}
runtime_names=['buoy_relay.py','aircraft_relay.py','bridge_common.py','mode_position.py','buoy_nmea.py','B_air_water_tilt15_472_v18_gps.lua']
with ZipFile(out/'単一GPS切替_B版v18_ラズパイとLua.zip') as original:
    for k in runtime_names:
        match,=[n for n in original.namelist() if Path(n).name==k]
        assert hashlib.sha256(original.read(match)).hexdigest()==hashes[k],k
with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=6) as z:
    for k,p in sorted(files.items()): z.write(p,k)
    z.writestr('SHA256SUMS.txt',''.join(f'{v}  {k}\n' for k,v in sorted(hashes.items())))
with ZipFile(archive) as z:
    assert z.testzip() is None
    assert all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in hashes.items())
print('Verified report and archive;',len(files),'files;',archive.stat().st_size,'bytes')
for k,r in records.items():
    print(k,r['passed'],r['max_valid_gps_m'],r['return_global_m'],r['sonar_stop_s'],r['mode_stop_s'],r['steady_water_nofix_gga'])
