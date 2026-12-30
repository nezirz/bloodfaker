"""Regenerate the English article from the benchmark evidence."""
from pathlib import Path
import csv
import json
from statistics import median
from html import escape
import markdown

root = Path(__file__).resolve().parent
data = root / "results"
names = {"blood4":"BloodFaker · 4 workers", "blood1":"BloodFaker · 1 worker",
         "exact":"Python · identical output", "node":"Faker.js", "mimesis":"Mimesis", "faker":"Python Faker"}

def read(name):
    with (data / name).open() as f:
        return list(csv.DictReader(f))

runs = read("runs.csv")
checks = {row["producer"]:row for row in read("validation.csv")}
meta = json.loads((data/"versions.json").read_text())
samples = {k:[float(r["seconds"]) for r in runs if r["producer"]==k] for k in names}
assert len(runs)==30 and all(len(v)==5 for v in samples.values())
assert all(int(r["rows"])==1000000 for r in runs+list(checks.values()))
assert len({checks[k]["sha256"] for k in ("exact","blood1","blood4")})==1
t = {k:median(v) for k,v in samples.items()}
table = ["| Producer | Median | Min – max | Rows/s |","|:--|--:|--:|--:|"]
bars = ""
for k in sorted(names,key=t.get):
    lo,hi = min(samples[k]),max(samples[k])
    table.append(f'| {names[k]} | {1000*t[k]:,.1f} ms | {1000*lo:,.1f} – {1000*hi:,.1f} ms | {1e6/t[k]:,.0f} |')
    bars += f'<div class="line"><span>{names[k]}</span><div><b style="width:{100*t[k]/max(t.values()):.3f}%"></b></div><strong>{1000*t[k]:,.1f} ms</strong></div>'
results = "\n".join(table)
first = int(checks["faker"]["first_names"])
last = int(checks["faker"]["last_names"])
md = f"""# One million names, six ways to generate them

We built BloodFaker to fill development databases. For a load test, we often care more about getting a million valid records quickly than we do about how often a particular surname occurs. How much time does that trade save?

On our {meta['cpu']}, BloodFaker with four workers took **{1000*t['blood4']:.1f} milliseconds** to generate and serialize one million records. Python Faker took **{t['faker']:.2f} seconds**. That gives us a {t['faker']/t['blood4']:.1f}× speedup for this command. The most useful comparison came from a smaller experiment where we made Python produce the exact same bytes.

## What we timed

Each process wrote a million lines of compact UTF-8 JSON to the operating system's null device. Every line contained a sequential ID and two names. Here is the BloodFaker command.

```sh
./bfake generate users --count 1000000 --seed 42 --threads 4 \\
  --fields id,first_name,last_name --format jsonl > /dev/null
```

The clock started before process launch and stopped at exit. That includes imports, initialization, sampling, serialization and output calls. Writing to a real drive or loading a database adds work that this test excludes.

## Five runs per producer

{results}

The four-worker run was {t['blood1']/t['blood4']:.2f}× as fast as the one-worker run. Holding BloodFaker to one worker, the median time ratios were {t['faker']/t['blood1']:.1f}× against Python Faker, {t['mimesis']/t['blood1']:.1f}× against Mimesis and {t['node']/t['blood1']:.1f}× against Faker.js. All three libraries used a single producer with their own English name providers and standard JSON encoders.

## Where the big number comes from

BloodFaker draws from 64 first names and 64 surnames. That caps the output at 4,096 different name pairs, even when all one million IDs are unique. We counted {first:,} distinct first names and {last:,} distinct surnames in the Python Faker sample. If a test needs broad name coverage, these workloads are materially different.

We wrote a second Python producer to control for those differences. It reads the same two lists, implements the same 64-bit mixing function and selects the same names for each ID. It even pre-escapes the names and uses a fixed string template to avoid a general JSON encoder in the loop.

The Python control took **{1000*t['exact']:.1f} ms**. With identical output, BloodFaker was **{t['exact']/t['blood1']:.2f}× faster with one worker** and **{t['exact']/t['blood4']:.2f}× faster with four**. These are the ratios we would use to estimate the gain over this particular hand-written Python fixture generator. They include the cost of Python's integer operations and process startup. Other implementations can produce different results.

## How we checked the output

We ran each producer again and parsed all six million JSON objects outside the timed tests. We checked the field order, each sequential ID and both nonempty name strings. The two BloodFaker configurations and the Python control produced identical SHA-256 digests across all {int(checks['exact']['bytes']):,} bytes.

```text
{checks['exact']['sha256']}
```

Stable results across worker counts come from deriving each row from the seed and its ID. Workers can generate independent chunks of 2,048 rows, and the writer emits chunks in order. Changing the scheduling leaves the fixture unchanged.

## Which workload fits?

For repeatable volume tests with a narrow schema, we would use BloodFaker. For tests of name diversity, pick a provider with a larger vocabulary or bring a representative dataset. For Rails seeding, measure the import as well. Foreign keys, indexes and the database writer may dominate total runtime.

## Reproduce the experiment

We ran one untimed 20,000-row process per producer, followed by five rounds in shuffled order with seed 42. Each measured run started a fresh process. Producers ran sequentially. We retained every sample and divided medians to compute speedups. This experiment covers one machine, one record shape and one dataset size.

- {meta['cpu']} · {meta['platform']}
- BloodFaker {meta['bfake']} · {meta['blood']} · release build
- Python {meta['python']} · Faker {meta['faker']} · Mimesis {meta['mimesis']}
- Node.js {meta['node']} · @faker-js/faker {meta['faker_js']}

Run these commands from a fresh copy of the package on macOS with Blood, Python and Node installed. The benchmark replaces the result files in that copy.

```sh
blood build --release -o bfake
python3 -m venv .venv
.venv/bin/python -m pip install -r benchmarks/requirements.txt
npm ci --prefix benchmarks --ignore-scripts
.venv/bin/python benchmark.py
.venv/bin/python benchmarks/report.py
```

[Raw timings](results/runs.csv) · [Output checks](results/validation.csv) · [Versions](results/versions.json) · [Runner](../benchmark.py) · [Python producers](names.py) · [JavaScript producer](names.mjs)
"""
(root/"bloodfaker.md").write_text(md)
# Keep the article portable by embedding the raw evidence and producer scripts.
body = markdown.markdown(md.split("[Raw timings]")[0], extensions=["tables","fenced_code"])
figure = '<figure><figcaption>Median elapsed time · shorter is faster</figcaption>'+bars+'</figure>'
body = body.replace("<table>",figure+'<div class="scroll"><table>').replace("</table>","</table></div>")
body += '<h2>Evidence and source</h2>'
for path in ["results/runs.csv","results/validation.csv","results/versions.json","../benchmark.py","names.py","names.mjs"]:
    body += f'<details><summary>{path}</summary><pre>{escape((root/path).read_text())}</pre></details>'
page = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>BloodFaker | One million names, six ways to generate them</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;padding:4vh 5vw 10vh;max-width:960px;color:#182731;background:#fcfaf6;font:19px/1.62 Georgia,serif}
header,figcaption,summary{font:700 13px/1.6 system-ui;color:#a11b38;letter-spacing:.06em}
header{border-bottom:2px solid;padding:12px 0}h1,h2{font:750 clamp(38px,6vw,68px)/1.04 system-ui;letter-spacing:-.05em}
h2{font-size:30px;margin-top:1.8em}strong{color:#941535}pre,.scroll{overflow:auto}pre{padding:20px;background:#152933;color:#fdf9ef;font:14px/1.65 monospace;border-radius:8px}
figure{margin:25px 0;background:#fff;padding:18px;border:1px solid #e1dfdb;border-radius:10px}
figcaption{margin-bottom:20px}.line{display:grid;grid-template-columns:196px 1fr 90px;align-items:center;gap:10px;margin:12px 0}
.line,table{font:14px/1.4 system-ui;font-variant-numeric:tabular-nums}.line div{background:#eeeae4}.line b{display:block;height:13px;background:#396b74}
.line:nth-of-type(-n+2) b{background:#ba2847}.line strong{text-align:right}
table{width:100%;border-collapse:collapse;white-space:nowrap}th,td{padding:10px 6px;border-bottom:1px solid #dcd8d1}
summary{padding:10px 0;cursor:pointer}details{border-top:1px solid #dcd8d1}
@media(max-width:620px){.line{grid-template-columns:1fr 90px}.line div{grid-column:1/3;grid-row:2}.line strong{grid-column:2;grid-row:1}body{font-size:17px}}
@media print{body{padding:0;font-size:12pt}pre{white-space:pre-wrap;overflow-wrap:anywhere}figure,table{break-inside:avoid}h2{break-after:avoid}}
</style><header>BLOODFAKER &nbsp; / &nbsp; PERFORMANCE NOTES &nbsp; 01</header><main>"""
(root/"bloodfaker.html").write_text(page+body+"</main></html>\n")
