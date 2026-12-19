import fs from 'node:fs/promises';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';

const requireBundled = createRequire(process.argv[2]);
const { Workbook, SpreadsheetFile } = await import(pathToFileURL(requireBundled.resolve('@oai/artifact-tool')));
const mono = (a,b) => `https://www.monotaro.com/p/${a}/${b}/`;
const acrylic = 'https://www.hazaiya.co.jp/products/detail/3317';
const rows = [
  ['止水','管側Oリング','ISO-E2000G','NBR-70、内径200 × 線径7.00 mm','Oリング.com',2,3,'個',866,'予備1個。管端と溝底の組付けすき間5.80 mm。','https://xn--o-7eu7hjb.com/?pid=86056004'],
  ['止水','蓋側Oリング','1517-44 / 50402635','森清化工 NBR-70、内径202.79 × 線径3.53 mm','モノタロウ',2,3,'個',439,'予備1個。常温淡水の試作用。溝深さ2.80 mm。',mono('5040','2635')],
  ['M6締結','通し棒','C10210000060000000 / 79680486','ステンレス M6×1.0、1,000 mm','モノタロウ',4,2,'本',null,'1 m材2本から約477.6 mmを4本。A2-70の指定可否を注文前に確認。',mono('7968','0486')],
  ['M6締結','六角ナット','M6 / 28763685','SUS304、並目、二面幅10 mm','モノタロウ',8,1,'袋（8個）',219,'通し棒1本につき両端に1個ずつ。',mono('2876','3685')],
  ['M6締結','外側座金','W00200600652002000','SUS、穴φ6.5（+0.3）× 外径φ20 × 厚さ2 mm','ネジのトミモリ',8,1,'袋（8枚）',null,'アクリル蓋との干渉を避ける外径φ20。','https://store.shopping.yahoo.co.jp/nejiya/w00200600652002000-b.html'],
  ['M6締結','内側の芯出し金属座','切削見積もり','貫通穴φ6.6、座面φ24 × 2 mm、突起φ11.7 × 2.5 mm','金属加工店',8,8,'個',null,'完成版STEPの内側金属座を提示。突起はスペーサー内に入る。',null],
  ['M6締結','スペーサー素材','15.0×1.5×2000 / 58066271','SUS304パイプ、外径φ15・内径φ12、2,000 mm','モノタロウ',4,1,'本',9348,'管が実測400 mmなら407.6 mmを4本。金属座を含む全長411.6 mm。',mono('5806','6271')],
  ['蓋固定','M5全ねじボルト','M5×50 / 28757805','SUS304、並目','モノタロウ',16,1,'袋（20本）',571,'別体の蓋押さえを片側8本で固定。',mono('2875','7805')],
  ['蓋固定','M5六角ナット','M5 / 28763676','SUS304、並目、二面幅8 mm','モノタロウ',16,2,'袋（10個）',120,'蓋押さえの裏側。',mono('2876','3676')],
  ['蓋固定','M5平座金','M5×12×0.8 / 28764148','ステンレス、外径φ12 × 厚さ0.8 mm','モノタロウ',32,2,'袋（20枚）',97,'ボルト頭側・ナット側に各1枚。',mono('2876','4148')],
  ['蓋材','穴なし蓋の板材','パラグラス透明キャスト','450×600 × 厚さ13 mm','はざいや',2,1,'原板',14670,'φ236 mmを2枚切り出す。掲載価格は原板のみ。',acrylic],
  ['蓋材','グランド側の水側板材','パラグラス透明キャスト','450×600 × 厚さ6 mm','はざいや',2,1,'原板',6390,'φ236 mmを2枚切り出す。STEPの取付穴はφ20.2 mm。実物の指定径で加工。',acrylic],
  ['蓋材','グランド側の内側補強板材','パラグラス透明キャスト','450×600 × 厚さ10 mm','はざいや',2,1,'原板',10910,'φ236 mmを2枚切り出す。ナット・工具逃げ穴φ34 mm。',acrylic],
  ['蓋材','アクリル面接着剤','キレークレ 501 Bタイプ','6 mm板と10 mm板の面接着','発研セイコー',2,1,'セット',null,'積層蓋2枚分の必要量と価格を確認。','https://kirei-kure.com/kireikure-b'],
  ['配線','ケーブルグランド','LAPP 53112025','M20×1.5、長ねじ12 mm、ケーブル外径7〜13 mm','Mouser日本',12,12,'個',null,'ケーブル径を測り、まず1個で6 mm板への取付を確認。','https://www.mouser.jp/ja/ProductDetail/LAPP/53112025'],
  ['配線','グランド用ロックナット','LAPP 52103020','M20×1.5、二面幅24 mm、厚さ3.5 mm','LAPP日本',12,12,'個',null,'板の内側で固定。グランドと同数。','https://www.lapp.com/ja/jp/skindicht-sm-m/p/52103020'],
  ['手持ち確認','VU200管','VU200 カット販売','400 mm、基準外径φ216 mm','work parts',1,0,'本',6971,'手持ちがなければ発注数を1。両端の最大外径と長さを測る。','https://work-parts.com/?gid=1750830&mode=grp'],
  ['手持ち確認','24 mmソケット','KTC B3-24-H / 60923926','外径φ32.5 mm、差込角9.5 mm','モノタロウ',1,0,'個',null,'手持ちがなければ発注数を1。φ34 mmの逃げ穴に使用。','https://www.monotaro.com/g/07870966/'],
  ['手持ち確認','M6ナット用ソケット','10 mm六角','ソケット外径φ20 mm以下','手持ち工具',1,0,'個',null,'手持ちがなければ発注数を1。アクリル外縁との干渉を確認。',null],
];

const workbook = Workbook.create();
const sheet = workbook.worksheets.add('購入一覧');
const range = s => sheet.getRange(s);
const start = 10;
const end = start+rows.length-1;
sheet.showGridLines = false;
range(`A1:M${end}`).format.font = {name:'Helvetica Neue',size:10,color:'#233B50'};
range(`A1:M${end}`).format.verticalAlignment = 'center';
const widths = {A:16,B:93,C:155,D:226,E:302,F:115,G:93,H:86,I:88,J:105,K:102,L:378,M:111};
for (const [col,w] of Object.entries(widths)) range(`${col}:${col}`).format.columnWidthPx = w;
range('A:A').format.columnWidth = 2.83203125;
range('B2').values = [['VU200水密容器の購入リスト']];
range('B2:M2').format.borders = {bottom:{style:'thin',color:'#A2BCCB'}};
range('B2').format.font = {name:'Helvetica Neue',size:14,bold:true,color:'#233B50'};
range('B2:M2').format.rowHeight = 22;
range('B3').values = [['購入一覧']];
range('B5').values = [['対象']];
range('C5').values = [['M6小型・12穴版。容器1本、完成蓋4枚（穴なし2枚＋グランド側2枚）']];
range('C5').format.font.italic = true;
range('B6').values = [['掲載価格の小計']];
range('C6').formulas = [[`=SUM(K${start}:K${end})`]];
range('F6').values = [['単価未確認件数']];
range('G6').formulas = [[`=COUNTIFS(H${start}:H${end},">0",K${start}:K${end},"未確認")`]];
range('I6').values = [['送料・加工代・フィラメントは別']];
range('B6:M6').format.fill = '#EAF2F7';
range('B6:M6').format.font.bold = true;
range('B6:M6').format.rowHeight = 20;
range('B7').values = [['発注数']];
range('C7').values = [['手持ち品は0にし、税込単価を確認できたら入力してください。使用数は装着数または切り出し数です。']];
range('C7').format.font.italic = true;
range('A9').values = [['x']];
range('A9').format.font.color = '#9AADB8';
range('B9:M9').values = [['区分','購入物','型番・注文コード','仕様','購入先','使用数','発注数','発注単位','税込単価 (円)','小計 (円)','注文・加工メモ','購入リンク']];
range('B9:M9').format.fill = '#F2F2F2';
range('B9:M9').format.font.bold = true;
range('B9:M9').format.horizontalAlignment = 'center';
range('B9:M9').format.rowHeight = 14;
range(`B${start}:M${end}`).values = rows.map(([kind,name,model,spec,vendor,used,ordered,unit,price,note,url]) => [
  kind,name,model,spec,vendor,used,ordered,unit,price,null,note,url ? '商品ページ' : null
]);
range(`K${start}:K${end}`).formulas = rows.map((_,i)=>{
  const r=start+i;
  return [`=IF(H${r}=0,"",IF(J${r}="","未確認",H${r}*J${r}))`];
});
range(`B${start}:M${end}`).format.rowHeight = 14;
range(`G${start}:H${end}`).setNumberFormat('#,##0');
range(`J${start}:K${end}`).setNumberFormat('#,##0');
range('C6').setNumberFormat('"¥"#,##0');
range(`H${start}:H${end}`).format.fill = '#FFF5D9';
range(`J${start}:J${end}`).format.fill = '#FFF5D9';
range(`K${start}:K${end}`).format.horizontalAlignment = 'right';
range(`L${start}:L${end}`).format.wrapText = true;
range(`M${start}:M${end}`).format.font.color = '#205B78';
range(`M${start}:M${end}`).format.font.underline = 'single';
for(let index=0;index<rows.length;index++){
  const row=index+start;
  if(index===0 || rows[index][0]!==rows[index-1][0]) {
    range(`B${row}:M${row}`).format.borders = {top:{style:'thin',color:'#C6D5DD'}};
    range(`B${row}`).format.font.bold = true;
  }
  if(rows[index][9].length>32) range(`B${row}:M${row}`).format.rowHeight = 31;
}
sheet.freezePanes.freezeRows(9);
const independent = rows.reduce((n,row)=> n+(row[8]===null ? 0 : row[6]*row[8]),0);
workbook.recalculate();
assert.equal(range('C6').values[0][0],independent);
assert.equal(range('G6').values[0][0],rows.filter(r=>r[6]>0 && r[8]===null).length);
range('H10').values = [[4]];
workbook.recalculate();
assert.equal(range('C6').values[0][0],independent+866);
range('H10').values = [[3]];
workbook.recalculate();
assert.equal(range('C6').values[0][0],independent);
const inspected=await workbook.inspect({kind:'table',range:'購入一覧!G9:K13',include:'values,formulas',tableMaxRows:5,tableMaxCols:5});
console.log(inspected.ndjson);
const preview=await workbook.render({sheetName:'購入一覧',range:`A1:M${end}`,scale:1,format:'png'});
await fs.writeFile('work/purchase_preview.png',new Uint8Array(await preview.arrayBuffer()));
const xlsx=await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save('outputs/VU200_M6_12穴_購入一覧.xlsx');
await fs.writeFile('work/purchase_links.json',JSON.stringify(rows.flatMap((r,i)=>r[10]?[[`M${i+start}`,r[10]]]:[])));
console.log(JSON.stringify({subtotal:independent,unpriced:range('G6').values[0][0],rows:rows.length}));
