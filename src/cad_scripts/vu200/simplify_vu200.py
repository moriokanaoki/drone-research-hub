from pathlib import Path
p=Path("work/vu200_purchase.mjs")
s=p.read_text(encoding="utf-8").split("const workbook = Workbook.create();",1)[0]
s+=r"""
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
range('B5').values=[['M6小型・12穴版。アクリルは完成蓋4枚分。']];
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
range('B20').values=[['注文時に確認']];
range('C20').values=[['M6通し棒の強度区分（A2-70を指定できるか）。']];
range('B19:C20').format.font={name:'Helvetica Neue',size:10,color:'#233B50'};
range('B19:C20').format.verticalAlignment='center';
range('B19:C20').format.rowHeight=18;
workbook.recalculate();
assert.equal(range('B7:B17').values.length,11);
const preview=await workbook.render({sheetName:'購入一覧',range:'A1:E20',scale:1,format:'png'});
await fs.writeFile('work/purchase_simple_preview.png',new Uint8Array(await preview.arrayBuffer()));
const out='outputs/VU200_購入一覧_11品.xlsx';
const xlsx=await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save(out);
await fs.writeFile('work/purchase_simple_links.json',JSON.stringify(listed.map((r,i)=>['E'+(start+i),r[10]])));
"""
Path("work/vu200_purchase_simple.mjs").write_text(s,encoding="utf-8")
