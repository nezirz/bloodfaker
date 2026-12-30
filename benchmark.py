"""Run from the repository root. Results are replaced on each run."""
import csv
import hashlib
import importlib.metadata
import json
import platform
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

N = 1_000_000
ROUNDS = 5
out = Path("benchmarks/results")
out.mkdir(exist_ok=True)
commands = {
    "blood1": ["./bfake", "generate", "users", "--fields", "id,first_name,last_name",
               "--format", "jsonl", "--seed", "42", "--threads", "1", "--count"],
    "blood4": ["./bfake", "generate", "users", "--fields", "id,first_name,last_name",
               "--format", "jsonl", "--seed", "42", "--threads", "4", "--count"],
    "faker": [sys.executable, "benchmarks/names.py", "faker"],
    "mimesis": [sys.executable, "benchmarks/names.py", "mimesis"],
    "node": ["node", "benchmarks/names.mjs"],
    "exact": [sys.executable, "benchmarks/names.py", "exact"],
}

def version(*args):
    return subprocess.check_output(args, text=True).strip()

meta = dict(platform=platform.platform(), cpu=version("sysctl","-n","machdep.cpu.brand_string"),
            python=platform.python_version(), node=version("node","--version"),
            blood=version("blood","--version"), bfake=version("./bfake","--version"),
            faker=importlib.metadata.version("Faker"), mimesis=importlib.metadata.version("mimesis"),
            faker_js=json.loads(Path("benchmarks/package.json").read_text())["dependencies"]["@faker-js/faker"])
(out/"versions.json").write_text(json.dumps(meta, indent=2)+"\n")
rng = random.Random(42)
times = {k: [] for k in commands}
with (out/"runs.csv").open("w", newline="") as log:
    writer = csv.writer(log, lineterminator="\n")
    writer.writerow(["round","position","producer","rows","seconds"])
    for key, cmd in commands.items():
        subprocess.run(cmd+["20000"], stdout=subprocess.DEVNULL, check=True)
    for r in range(1, ROUNDS+1):
        order = list(commands)
        rng.shuffle(order)
        for position, key in enumerate(order, 1):
            start = time.perf_counter_ns()
            subprocess.run(commands[key]+[str(N)], stdout=subprocess.DEVNULL, check=True)
            elapsed = (time.perf_counter_ns()-start)/1e9
            times[key].append(elapsed)
            writer.writerow([r,position,key,N,elapsed])
            log.flush()
        print("Finished round", r, flush=True)

for key, samples in times.items():
    print(key, min(samples), statistics.median(samples), max(samples), flush=True)

# Validate an independent full run, outside the timed region.
with (out/"validation.csv").open("w", newline="") as log:
    writer = csv.writer(log, lineterminator="\n")
    writer.writerow(["producer","rows","bytes","first_names","last_names","sha256"])
    hashes = {}
    for key, cmd in commands.items():
        digest = hashlib.sha256()
        first, last = set(), set()
        size = total = 0
        with subprocess.Popen(cmd+[str(N)], stdout=subprocess.PIPE) as proc:
            for total, line in enumerate(proc.stdout, 1):
                obj = json.loads(line)
                assert list(obj) == ["id","first_name","last_name"] and obj["id"] == total
                for field, names in (("first_name",first),("last_name",last)):
                    assert isinstance(obj[field], str) and obj[field].strip()
                    names.add(obj[field])
                digest.update(line)
                size += len(line)
        assert proc.returncode == 0 and total == N
        hashes[key] = digest.hexdigest()
        writer.writerow([key,total,size,len(first),len(last),hashes[key]])
        log.flush()
    assert hashes["blood1"] == hashes["blood4"] == hashes["exact"]
