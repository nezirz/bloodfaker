# One million names, six ways to generate them

We built BloodFaker to fill development databases. For a load test, we often care more about getting a million valid records quickly than we do about how often a particular surname occurs. How much time does that trade save?

On our Apple M2 Max, BloodFaker with four workers took **36.9 milliseconds** to generate and serialize one million records. Python Faker took **4.77 seconds**. That gives us a 129.2× speedup for this command. The most useful comparison came from a smaller experiment where we made Python produce the exact same bytes.

## What we timed

Each process wrote a million lines of compact UTF-8 JSON to the operating system's null device. Every line contained a sequential ID and two names. Here is the BloodFaker command.

```sh
./bfake generate users --count 1000000 --seed 42 --threads 4 \
  --fields id,first_name,last_name --format jsonl > /dev/null
```

The clock started before process launch and stopped at exit. That includes imports, initialization, sampling, serialization and output calls. Writing to a real drive or loading a database adds work that this test excludes.

## Five runs per producer

| Producer | Median | Min – max | Rows/s |
|:--|--:|--:|--:|
| BloodFaker · 4 workers | 36.9 ms | 36.2 – 41.1 ms | 27,088,128 |
| BloodFaker · 1 worker | 104.8 ms | 103.9 – 105.5 ms | 9,539,971 |
| Python · identical output | 644.5 ms | 636.2 – 653.9 ms | 1,551,658 |
| Faker.js | 1,143.5 ms | 1,139.0 – 1,170.8 ms | 874,537 |
| Mimesis | 2,668.8 ms | 2,635.3 – 2,695.8 ms | 374,702 |
| Python Faker | 4,771.0 ms | 4,747.0 – 4,895.7 ms | 209,599 |

The four-worker run was 2.84× as fast as the one-worker run. Holding BloodFaker to one worker, the median time ratios were 45.5× against Python Faker, 25.5× against Mimesis and 10.9× against Faker.js. All three libraries used a single producer with their own English name providers and standard JSON encoders.

## Where the big number comes from

BloodFaker draws from 64 first names and 64 surnames. That caps the output at 4,096 different name pairs, even when all one million IDs are unique. We counted 690 distinct first names and 1,000 distinct surnames in the Python Faker sample. If a test needs broad name coverage, these workloads are materially different.

We wrote a second Python producer to control for those differences. It reads the same two lists, implements the same 64-bit mixing function and selects the same names for each ID. It even pre-escapes the names and uses a fixed string template to avoid a general JSON encoder in the loop.

The Python control took **644.5 ms**. With identical output, BloodFaker was **6.15× faster with one worker** and **17.46× faster with four**. These are the ratios we would use to estimate the gain over this particular hand-written Python fixture generator. They include the cost of Python's integer operations and process startup. Other implementations can produce different results.

## How we checked the output

We ran each producer again and parsed all six million JSON objects outside the timed tests. We checked the field order, each sequential ID and both nonempty name strings. The two BloodFaker configurations and the Python control produced identical SHA-256 digests across all 55,124,849 bytes.

```text
5c5e69b4a39d2b4ca5603d9dca98dbebca8059e0c6ea1d42250585a060ee525a
```

Stable results across worker counts come from deriving each row from the seed and its ID. Workers can generate independent chunks of 2,048 rows, and the writer emits chunks in order. Changing the scheduling leaves the fixture unchanged.

## Which workload fits?

For repeatable volume tests with a narrow schema, we would use BloodFaker. For tests of name diversity, pick a provider with a larger vocabulary or bring a representative dataset. For Rails seeding, measure the import as well. Foreign keys, indexes and the database writer may dominate total runtime.

## Reproduce the experiment

We ran one untimed 20,000-row process per producer, followed by five rounds in shuffled order with seed 42. Each measured run started a fresh process. Producers ran sequentially. We retained every sample and divided medians to compute speedups. This experiment covers one machine, one record shape and one dataset size.

- Apple M2 Max · macOS-27.2.1-arm64-arm-64bit-Mach-O
- BloodFaker 0.2.0 · blood 0.0.26 (#26b18274, store vintage #33f2e756) · release build
- Python 3.14.7 · Faker 40.83.0 · Mimesis 23.0.0
- Node.js v24.19.0 · @faker-js/faker 10.6.0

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
