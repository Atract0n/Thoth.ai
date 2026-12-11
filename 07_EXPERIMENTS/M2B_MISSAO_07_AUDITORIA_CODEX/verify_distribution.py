import csv, hashlib, io, re, tomllib
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

root = Path("07_EXPERIMENTS")
p9 = root / "M2B_EVIDENCE_PACK_v0.7.0.dev9"
p8 = root / "M2B_EVIDENCE_PACK_v0.7.0.dev8"
manifest = (p9 / "M2B_DEV9_SHA256_MANIFEST.md").read_text(encoding="utf-8-sig")
sections = re.split(r"(?m)^## ", manifest)

def rows(section):
    return [(name, int(size), digest.lower()) for name, size, digest in
            re.findall(r"\| `([^`]+)` \| `(\d+)` \| `([0-9A-F]{64})` \|", section)]

def sha(data):
    return hashlib.sha256(data).hexdigest()

for name, size, digest in rows(sections[1]):
    data = (p9 / name).read_bytes()
    assert (len(data), sha(data)) == (size, digest), name
assert len(rows(sections[1])) == 14

def archive(path):
    with ZipFile(path) as z:
        assert z.testzip() is None
        names = z.namelist()
        assert len(names) == len(set(names))
        return {name: z.read(name) for name in names}

z9 = archive(next(p9.glob("*.zip")))
w9 = archive(next(p9.glob("*.whl")))
for data, section, expected in [(z9, sections[2], 117), (w9, sections[3], 59)]:
    entries = rows(section)
    assert len(entries) == len(data) == expected
    assert {name for name, _, _ in entries} == data.keys()
    for name, size, digest in entries:
        assert (len(data[name]), sha(data[name])) == (size, digest), name

z8_path = next(p8.glob("*.zip"))
assert sha(z8_path.read_bytes()).upper() == "B8E81E01CD44D62C60D41FB78218C5F5EB2BCDDFF69A3FE69019B30460733BBB"
z8 = archive(z8_path)
counts = Counter("adicionado" if n not in z8 else "removido" if n not in z9
                 else "preservado" if z8[n] == z9[n] else "modificado"
                 for n in z8.keys() | z9.keys())
assert counts == {"adicionado": 1, "modificado": 5, "preservado": 111}
payload = {name: data for name, data in w9.items() if ".dist-info/" not in name}
assert len(payload) == 54
package_dirs = tomllib.loads(z9["pyproject.toml"].decode())["tool"]["setuptools"]["package-dir"]
for name, data in payload.items():
    packages = [pkg for pkg in package_dirs if name.startswith(pkg.replace(".", "/") + "/")]
    package = max(packages, key=len)
    suffix = name.removeprefix(package.replace(".", "/") + "/")
    assert z9[package_dirs[package] + "/" + suffix] == data, name
import base64
record = next(name for name in w9 if name.endswith(".dist-info/RECORD"))
entries = list(csv.reader(io.StringIO(w9[record].decode())))
assert len(entries) == 59 and {name for name, _, _ in entries} == w9.keys()
for name, hash_value, size in entries:
    if name == record:
        assert not hash_value and not size
    else:
        digest = base64.urlsafe_b64encode(bytes.fromhex(sha(w9[name]))).decode().rstrip("=")
        assert hash_value == "sha256=" + digest and int(size) == len(w9[name]), name
print("PASS: 14 SHA-256 externos; ZIP 117; wheel 59; RECORD 59; paridade ZIP/wheel 54; delta DEV8→DEV9: 1/5/0/111.")

