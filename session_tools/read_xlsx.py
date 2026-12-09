import zipfile, re, sys, xml.etree.ElementTree as ET
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
def read(path):
    z = zipfile.ZipFile(path)
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
            ss.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    sheets = sorted(n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml", n))
    out = {}
    for sh in sheets:
        rows = []
        for row in ET.fromstring(z.read(sh)).iter("{%s}row" % NS["m"]):
            cells = {}
            for c in row.findall("m:c", NS):
                col = re.match(r"[A-Z]+", c.get("r")).group()
                v = c.find("m:v", NS); t = c.get("t")
                if t == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter("{%s}t" % NS["m"]))
                elif v is None: val = ""
                elif t == "s": val = ss[int(v.text)]
                else: val = v.text
                cells[col] = val
            rows.append(cells)
        out[sh] = rows
    return out
if __name__ == "__main__":
    data = read(sys.argv[1])
    for sh, rows in data.items():
        cols = sorted({c for r in rows for c in r}, key=lambda c: (len(c), c))
        print(f"== {sh}: {len(rows)} rows, columns {cols}")
        for r in rows[: int(sys.argv[2]) if len(sys.argv) > 2 else 5]:
            print(" | ".join(r.get(c, "") for c in cols)[:250])
