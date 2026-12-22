const fs = require('node:fs');
const path = require('node:path');
const { outDir, requiredOutputs } = require('./privacy-core-wasm-paths.cjs');

const missing = requiredOutputs.filter((name) => !fs.existsSync(path.join(outDir, name)));

if (missing.length > 0) {
  console.error(
    `The privacy core wasm is not built (missing ${missing.join(', ')} in ${outDir}).\n` +
      'It is generated from privacy-core/ and is not committed. Run: npm run build:privacy-core-wasm',
  );
  process.exit(1);
}
