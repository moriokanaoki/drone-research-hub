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


const indexes = [0,1,2,3,4,7,8,9,10,11,12];
const listed = indexes.map(i=>rows[i]);
const workbook = Workbook.create();
const sheet = workbook.worksheets.add('購入一覧');
const range = address => sheet.getRange(address);
const start=7;
const end=start+listed.length-1;
sheet.showGridLines = false;
range('A:A').format.columnWidth = 2.83203125;
for(const [column,width] of Object.entries({B:180,C:415,D:145,E:135})) {
  range(column+':'+column).format.columnWidthPx=width;
}
range('B2:E17').format.font={name:'Helvetica Neue',size:10,color:'#233B50'};
range('B2:E17').format.verticalAlignment='center';
range('B2').values=[['VU200 購入品']];
range('B2').format.font={name:'Helvetica Neue',size:14,bold:true,color:'#233B50'};
range('B2:E2').format.rowHeight=23;
range('B2:E2').format.borders={bottom:{style:'thin',color:'#A2BCCB'}};
range('B3').values=[['購入一覧']];
range('B6:E6').values=[['品名','型番・発注仕様','発注数','購入先']];
range('B6:E6').format.fill='#F2F2F2';
range('B6:E6').format.font.bold=true;
range('B6:E6').format.horizontalAlignment='center';
range('B6:E6').format.rowHeight=14;
range('B7:E17').values=listed.map((r,j)=>[
  ['管側Oリング','蓋側Oリング','M6通し棒','M6六角ナット','M6外側座金',
   'M5全ねじボルト','M5六角ナット','M5平座金','穴なし蓋の板材',
   'グランド側の水側板材','グランド側の内側補強板材'][j],
  [
    'ISO-E2000G ／ 内径200 × 線径7.00 mm',
    '1517-44 ／ 50402635 ／ 内径202.79 × 線径3.53 mm',
    'C10210000060000000 ／ 79680486 ／ M6×1.0 × 1,000 mm',
    '28763685 ／ SUS304・M6並目、二面幅10 mm',
    'W00200600652002000 ／ SUS・φ6.5 × φ20 × 厚さ2 mm',
    '28757805 ／ SUS304・M5×50 全ねじ',
    '28763676 ／ SUS304・M5並目',
    '28764148 ／ ステンレス・外径φ12 × 厚さ0.8 mm',
    '透明キャスト ／ 450×600 × 厚さ13 mm',
    '透明キャスト ／ 450×600 × 厚さ6 mm',
    '透明キャスト ／ 450×600 × 厚さ10 mm',
  ][j],
  ['3個（予備1）','3個（予備1）','2本','1袋（8個）','1袋（8枚）',
   '1袋（20本）','2袋（計20個）','2袋（計40枚）','原板1枚（蓋2枚分）',
   '原板1枚（蓋2枚分）','原板1枚（蓋2枚分）'][j],
  r[4]
]);
range('B7:E17').format.rowHeight=14;
range('D7:D17').format.horizontalAlignment='center';
range('E7:E17').format.font.color='#205B78';
range('E7:E17').format.font.underline='single';
for(const r of [9,12,15])range('B'+r+':E'+r).format.borders={top:{style:'thin',color:'#C6D5DD'}};
range('B19').values=[['切り出し寸法']];
range('C19').values=[['通し棒は約477.6 mmを4本。各アクリル原板からφ236 mmを2枚。']];
range('B19:C20').format.font={name:'Helvetica Neue',size:10,color:'#233B50'};
range('B19:C20').format.verticalAlignment='center';
range('B19:C20').format.rowHeight=18;
workbook.recalculate();
assert.equal(range('B7:B17').values.length,11);
const preview=await workbook.render({sheetName:'購入一覧',range:'A1:E20',scale:1,format:'png'});
await fs.writeFile('work/purchase_simple_preview.png',new Uint8Array(await preview.arrayBuffer()));
const out='outputs/VU200_購入一覧_指定分.xlsx';
const xlsx=await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save(out);
await fs.writeFile('work/purchase_simple_links.json',JSON.stringify(listed.map((r,i)=>['E'+(start+i),r[10]])));
