const path = require('node:path');
const fs = require('node:fs');

const frontendDir = path.resolve(__dirname, '..');
const repoRoot = path.resolve(frontendDir, '..');
const outDir = path.join(frontendDir, 'src', 'mesh', 'privacyCoreWasm');
const lockfile = path.join(repoRoot, 'privacy-core', 'Cargo.lock');
const requiredOutputs = ['privacy_core.js', 'privacy_core.d.ts', 'privacy_core_bg.wasm', 'privacy_core_bg.wasm.d.ts'];

function lockedWasmBindgenVersion() {
  const lock = fs.readFileSync(lockfile, 'utf8');
  const match = lock.match(/\[\[package\]\]\r?\nname = "wasm-bindgen"\r?\nversion = "([^"]+)"/);
  if (!match) {
    throw new Error(`wasm-bindgen is not locked in ${lockfile}`);
  }
  return match[1];
}

module.exports = { frontendDir, repoRoot, outDir, requiredOutputs, lockedWasmBindgenVersion };
