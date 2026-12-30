"""One producer per process. Keep benchmark orchestration outside this file."""
import json
import sys

mode, count = sys.argv[1], int(sys.argv[2])
if mode == "exact":
    import re
    from pathlib import Path
    source = Path("faker.blood").read_text()
    first, last = [re.search(rf'{key}: "([^"]+)"', source)[1].split()
                   for key in ("first", "last")]
    assert len(first) == len(last) == 64
    # Pre-escape the small dictionaries once, then assemble the fixed schema.
    first = [json.dumps(s) for s in first]
    last = [json.dumps(s) for s in last]
    mask = (1 << 64) - 1

    def mix(x):
        z = (x + 0x9e3779b97f4a7c15) & mask
        z = ((z ^ (z >> 30)) * 0xbf58476d1ce4e5b9) & mask
        z = ((z ^ (z >> 27)) * 0x94d049bb133111eb) & mask
        return z ^ (z >> 31)

    seed = mix(42)

    def row(i):
        n = mix(i ^ seed)
        return f'{{"id":{i},"first_name":{first[n & 63]},"last_name":{last[(n >> 8) & 63]}}}\n'
else:
    if mode == "faker":
        from faker import Faker
        person = Faker("en_US")
        person.seed_instance(42)
    elif mode == "mimesis":
        from mimesis import Person
        person = Person("en", seed=42)
    else:
        raise ValueError(mode)
    encode = json.JSONEncoder(ensure_ascii=False, separators=(",", ":")).encode

    def row(i):
        return encode({"id": i, "first_name": person.first_name(),
                       "last_name": person.last_name()}) + "\n"

for start in range(1, count+1, 2048):
    sys.stdout.write("".join(row(i) for i in range(start, min(start+2048, count+1))))
