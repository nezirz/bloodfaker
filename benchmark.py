"""Run from the package root with Faker 40.83.0 installed."""
import json
import subprocess
import sys
import time
import statistics

if sys.argv[1:] and sys.argv[1] == "python":
    from faker import Faker
    fake = Faker("en_US")
    fake.seed_instance(42)
    for i in range(1, int(sys.argv[2])+1):
        print(json.dumps(dict(id=i, first_name=fake.first_name(), last_name=fake.last_name()),
                         ensure_ascii=False, separators=(",", ":")))
else:
    for count in [100000, 1000000]:
        for mode in ["1", "4", "python"]:
            command = ([sys.executable, __file__, mode, str(count)] if mode == "python" else
                       ["./bfake", "generate", "users", "--count", str(count), "--threads", mode,
                        "--fields", "id,first_name,last_name", "--format", "jsonl"])
            times = []
            for _ in range(3 if count == 100000 else 1):
                start = time.perf_counter()
                subprocess.run(command, stdout=subprocess.DEVNULL, check=True)
                times.append(time.perf_counter()-start)
            print(count, mode, times, statistics.median(times), flush=True)
