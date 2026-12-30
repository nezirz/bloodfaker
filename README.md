# BloodFaker 0.2.0

Generate synthetic fixtures locally with a native Blood executable. No Python or server is required at runtime. The bundled binary targets macOS arm64. Build from the package root with Blood 0.0.26.

```sh
blood build --release -o bfake
./bfake generate customers --locale bs_BA --count 5
./bfake generate users --count 1000000 --format jsonl --out users.jsonl
./bfake generate products --seed 7 --threads 4 --format csv --out products.csv
./bfake generate staff --fields employee_id:id,display_name:name,age,email --format sql
./bfake --help
```

## Rails seeds

```sh
./bfake schema example.rb --rows 7 --size products:13 --size orders:300 --size order_items:3900 --out seed.sql
./bfake schema db/schema.rb --rows 1000 --locale bs_BA --seed 42 --out fixtures.sql
```

Use an empty development database with the tables already created. Review the generated INSERT statements before loading them. IDs start at one. If your database uses independent sequences, reset them after import. The CLI only emits SQL and never connects to the database.

The parser reads a subset of Rails schema.rb as text without executing Ruby. It handles one-line declarations inside quoted create_table blocks with |t|, implicit integer IDs, id: false join tables, t.timestamps, inline t.index arrays with unique: true, and explicit add_foreign_key declarations with an optional quoted column. The default key removes a trailing s or converts ies to y. Specify the column explicitly for irregular names. Only declared foreign keys are linked.

Parents are emitted first. --rows sets the default per table and --size overrides individual counts. References rotate through parent IDs. For supported compound indexes the generator enumerates distinct parent tuples. An impossible or unsupported unique index, cycle, or missing parent can prevent generation. Planning errors leave existing files intact.

Supported data includes strings, text, integer and bigint, booleans, date and datetime, decimal and float, JSON objects and UUID values. Unknown text fields receive a column-based label. The generator does not model application rules, length limits, arbitrary precision, custom primary keys, polymorphic references, triggers, SQL expressions or check constraints. Avoid dynamic Ruby, multiline declarations and standalone indexes. Declarations outside the recognized subset can be ignored or rejected. Verify results against the target schema. SQLite is used for integration tests.

## Output contract

- Presets include users, customers, companies and products. Use any ASCII identifier as a table with --fields. Each comma-separated field accepts an optional alias as column:provider.
- Providers include id, first_name, last_name, name, email, city, country, company, age, product, sku, price_cents, username, domain, url, slug, address, date, datetime, boolean, integer, decimal and uuid. IDs, ages and prices are integers in JSON and SQL. IDs start at 1. Emails use example.com. IDs, SKUs and emails are unique within a run.
- The default is 10 JSON records with seed 42 and en_US. Choose bs_BA for Bosnian names, companies, cities and country. Product labels are English. The curated pools have 64 first names and 64 surnames per locale. Names and companies repeat. This is an independent subset inspired by Python Faker. It does not reproduce Faker's output or distributions.
- Counts range from 0 to one billion. Seeds range from 0 to 18446744073709551614. The same seed and version produce stable rows across formats and thread settings. Data is synthetic and unsuitable for generating credentials.
- Output goes to stdout unless --out is supplied. A successful file export atomically replaces the destination. SQL uses double-quoted identifiers and single-row INSERT statements for an existing table with matching columns.
- Each worker processes 2,048 rows per chunk. --threads limits concurrent chunks to 1–32 (default 4). The runtime schedules the workers. Memory usage depends on batch width and column count.

## Blood API

Within this package use the public functions in faker.blood. Create the dataset once and reuse it across rows. Pass a known provider name. Unknown names return an empty string at the library level and are rejected by the CLI.

```blood
let d = dataset(true)
let full_name = value(d, "name", 1, 42)
let email = value(d, "email", 1, 42)
```

## Verification

```sh
blood check
blood lint
blood test
blood build --release -o bfake
python3 verify.py
python3 -m venv .venv
.venv/bin/python -m pip install Faker==40.83.0
.venv/bin/python benchmark.py
```

The CLI checks parse JSON, JSONL and CSV, execute SQL in SQLite, compare thread settings and exercise invalid arguments and file output.

## Local measurements

Apple M2 Max, macOS arm64, Blood 0.0.26 release, Python 3.14 with Faker 40.83.0. Each process emits compact en_US JSONL with id, first_name and last_name to /dev/null. Wall times include process startup and serialization.

| Rows | BloodFaker 1 worker | BloodFaker 4 workers | Python Faker |
|---:|---:|---:|---:|
| 100,000 (median of 3) | 0.0137 s | 0.0072 s | 0.668 s |
| 1,000,000 (single run) | 0.1076 s | 0.0368 s | 5.550 s |

Python Faker uses a richer provider and weighting system. These measurements compare specific end-to-end workflows with different sampling models and concurrency. They cannot isolate language performance.
