import { fakerEN_US as faker } from "@faker-js/faker";
import { writeSync } from "node:fs";

faker.seed(42);
const count = Number(process.argv[2]);
let batch = "";
function flush() {
  const data = Buffer.from(batch);
  let offset = 0;
  while (offset < data.length) offset += writeSync(1, data, offset);
  batch = "";
}
for (let id = 1; id <= count; id++) {
  batch += JSON.stringify({id, first_name: faker.person.firstName(), last_name: faker.person.lastName()}) + "\n";
  if (id % 2048 === 0) flush();
}
if (batch) flush();
