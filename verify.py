"""Exercise the release executable using independent standard-library parsers."""
import csv
import io
import json
import sqlite3
import subprocess
import tempfile
from pathlib import Path

def run(*args, table="users"):
    return subprocess.check_output(["./bfake", "generate", table, *args])

for locale in ("bs_BA", "en_US"):
    args = ["--locale", locale, "--count", "17405", "--seed", "17"]
    raw = run(*args)
    assert raw == run(*args, "--threads", "1")
    rows = json.loads(raw)
    assert [r["id"] for r in rows] == list(range(1,17406))
    assert len({r["email"] for r in rows}) == len(rows)
    assert rows == [json.loads(s) for s in run(*args,"--format","jsonl").splitlines()]
    reader = csv.DictReader(io.StringIO(run(*args,"--format","csv").decode()))
    assert [dict(r,id=int(r["id"])) for r in reader] == rows
    db = sqlite3.connect(":memory:")
    db.execute("create table users(id primary key, first_name, last_name, email unique, city, country)")
    db.executescript(run(*args,"--format","sql").decode())
    assert db.execute("select * from users order by id").fetchall() == [tuple(r.values()) for r in rows]
    db.close()
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "rows.json"
        f.write_text("old")
        assert not run(*args, "--out", f)
        assert f.read_bytes() == raw
for table in ("products", "companies", "customers"):
    assert len(json.loads(run(table=table))) == 10
assert not json.loads(run("--count","0"))
assert run("--count","0","--format","jsonl") == b""
assert run("--seed","1") != run("--seed","2")
assert json.loads(run("--fields","person:name,years:age",table="staff"))[0].keys() == {"person","years"}
for option, val in [("--count","-1"),("--threads","0"),("--format","xml"),("--fields","id,ID:id"),
                    ("--fields","bad"),("--fields","x):id"),("--locale","xx"),("--out","/no/such/dir/file")]:
    r = subprocess.run(["./bfake","generate","users",option,val],capture_output=True)
    assert r.returncode and not r.stdout, (option,val)
print("CLI checks passed")

from datetime import date, datetime
from uuid import UUID

extra = json.loads(run("--fields","username,url,domain,slug,address,date,datetime,integer,decimal,boolean,uuid"))
for r in extra:
    date.fromisoformat(r["date"])
    datetime.fromisoformat(r["datetime"])
    assert UUID(r["uuid"]).version == 4
    assert isinstance(r["boolean"], bool)
    assert isinstance(r["integer"], int)
    assert isinstance(r["decimal"], float)

cmd = ["./bfake","schema","example.rb","--rows","7","--size","products:13",
       "--size","orders:300","--size","order_items:3900","--locale","bs_BA"]
sql = subprocess.check_output(cmd)
assert sql == subprocess.check_output(cmd + ["--threads","1"])
db = sqlite3.connect(":memory:")
db.executescript("""
PRAGMA foreign_keys = ON;
CREATE TABLE users(id INTEGER PRIMARY KEY, name, email TEXT UNIQUE NOT NULL, active, birthday);
CREATE TABLE products(id INTEGER PRIMARY KEY, sku TEXT UNIQUE NOT NULL, title, price_cents);
CREATE TABLE orders(id INTEGER PRIMARY KEY, buyer_id INTEGER NOT NULL REFERENCES users, total, created_at, updated_at);
CREATE TABLE order_items(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders,
product_id INTEGER NOT NULL REFERENCES products, quantity, UNIQUE(order_id,product_id));
""")
db.executescript(sql.decode())
assert db.execute("PRAGMA foreign_key_check").fetchall() == []
assert db.execute("SELECT count(*),count(distinct buyer_id) FROM orders").fetchone() == (300,7)
assert db.execute("SELECT count(*) FROM order_items").fetchone() == (3900,)
db.close()
with tempfile.TemporaryDirectory() as tmp:
    dest = Path(tmp)/"seed.sql"
    subprocess.run(cmd+["--out",dest],check=True)
    assert dest.read_bytes() == sql
    bad = Path(tmp)/"bad.rb"
    cyclic = Path("example.rb").read_text().replace('t.string "name"', 't.integer "order_id"')
    bad.write_text(cyclic+'\nadd_foreign_key "users", "orders"\n')
    for args in (cmd[:-4]+["--size","order_items:3901"],cmd+["--size","users:0"],
                 cmd+["--size","unknown:2"],["./bfake","schema",bad]):
        r = subprocess.run(args+["--out",dest],capture_output=True)
        assert r.returncode == 2 and dest.read_bytes() == sql, r
print("Schema and provider checks passed")
