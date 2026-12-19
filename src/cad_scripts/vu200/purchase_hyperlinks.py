import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

path = Path(sys.argv[1]) if len(sys.argv)>1 else next(Path("outputs").glob("VU200_M6_12*.xlsx"))
manifest = Path(sys.argv[2]) if len(sys.argv)>2 else Path("work/purchase_links.json")
links = json.loads(manifest.read_text(encoding="utf-8"))
sheet = "xl/worksheets/sheet1.xml"
rels_path = "xl/worksheets/_rels/sheet1.xml.rels"
ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
doc_rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
pkg_rel = "http://schemas.openxmlformats.org/package/2006/relationships"
ET.register_namespace("", ns)
ET.register_namespace("r", doc_rel)

with ZipFile(path) as archive:
    entries = {i.filename: (i, archive.read(i)) for i in archive.infolist()}
root = ET.fromstring(entries[sheet][1])
rels = ET.fromstring(entries[rels_path][1]) if rels_path in entries else ET.Element(f"{{{pkg_rel}}}Relationships")
all_links = ET.Element(f"{{{ns}}}hyperlinks")
later_tags = {"printOptions","pageMargins","pageSetup","headerFooter","rowBreaks","colBreaks",
              "customProperties","cellWatches","ignoredErrors","smartTags","drawing","legacyDrawing",
              "legacyDrawingHF","picture","oleObjects","controls","webPublishItems","tableParts","extLst"}
idx = next((i for i,e in enumerate(root) if e.tag.split("}")[-1] in later_tags),len(root))
root.insert(idx,all_links)
for i,(cell,url) in enumerate(links,1):
    key = f"purchaseLink{i}"
    ET.SubElement(all_links,f"{{{ns}}}hyperlink",{"ref":cell,f"{{{doc_rel}}}id":key})
    ET.SubElement(rels,f"{{{pkg_rel}}}Relationship",{
        "Id":key, "Type":f"{doc_rel}/hyperlink", "Target":url, "TargetMode":"External",
    })
temp = Path("work/purchase_with_links.xlsx")
with ZipFile(temp,"w") as archive:
    for name,(info,data) in entries.items():
        if name == sheet:
            data = ET.tostring(root,encoding="utf-8",xml_declaration=True)
        if name == rels_path:
            data = ET.tostring(rels,encoding="utf-8",xml_declaration=True)
        archive.writestr(info,data)
    if rels_path not in entries:
        archive.writestr(rels_path,ET.tostring(rels,encoding="utf-8",xml_declaration=True))
temp.replace(path)
with ZipFile(path) as archive:
    assert archive.testzip() is None
    output_rels = ET.fromstring(archive.read(rels_path))
    output_sheet = ET.fromstring(archive.read(sheet))
    targets = {row.get("Id"):row.get("Target") for row in output_rels}
    actual = [(node.get("ref"), targets[node.get(f"{{{doc_rel}}}id")])
              for node in output_sheet.find(f"{{{ns}}}hyperlinks")]
    assert actual == [tuple(x) for x in links]
    cells = {node.get("r"): node for node in output_sheet.findall(f".//{{{ns}}}c")}
    if len(sys.argv)==1:
        for address in ("C6","G6","K10","K11","K12","K28"):
            assert cells[address].find(f"{{{ns}}}f") is not None
    assert all(address in cells for address,_ in actual)
    assert not [cell.get("r") for cell in cells.values() if cell.get("t")=="e"]
print(f"Verified {len(links)} native hyperlinks and checked the saved worksheet")
