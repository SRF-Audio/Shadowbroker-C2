const { execFileSync } = require('node:child_process');
const path = require('node:path');
const fs = require('node:fs');
const {
  repoRoot,
  outDir,
  requiredOutputs,
  lockedWasmBindgenVersion,
} = require('./privacy-core-wasm-paths.cjs');

const privacyCoreManifest = path.join(repoRoot, 'privacy-core', 'Cargo.toml');
const { assertNoBuildMachinePaths, remapRustEnv } = require(
  path.join(repoRoot, 'desktop-shell', 'tauri-skeleton', 'scripts', 'build-privacy.cjs'),
);
const wasmPath = path.join(
  repoRoot,
  'privacy-core',
  'target',
  'wasm32-unknown-unknown',
  'release',
  'privacy_core.wasm',
);

function run(bin, args) {
  execFileSync(bin, args, {
    cwd: repoRoot,
    env: remapRustEnv(),
    stdio: 'inherit',
  });
}

function assertWasmBindgenMatchesLock() {
  const wanted = lockedWasmBindgenVersion();
  let found;
  try {
    found = execFileSync('wasm-bindgen', ['--version'], { encoding: 'utf8' }).trim();
  } catch {
    found = null;
  }
  if (found !== `wasm-bindgen ${wanted}`) {
    console.error(
      `wasm-bindgen-cli ${wanted} is required (privacy-core/Cargo.lock), found ${found ?? 'none'}.\n` +
        `Install it with: cargo install wasm-bindgen-cli --version ${wanted} --locked`,
    );
    process.exit(1);
  }
}

assertWasmBindgenMatchesLock();
fs.rmSync(outDir, { recursive: true, force: true });
fs.mkdirSync(outDir, { recursive: true });

run('rustup', ['target', 'add', 'wasm32-unknown-unknown']);
run('cargo', ['build', '--target', 'wasm32-unknown-unknown', '--release', '--manifest-path', privacyCoreManifest]);
run('wasm-bindgen', ['--target', 'web', '--out-dir', outDir, wasmPath]);
assertNoBuildMachinePaths([outDir]);

const missing = requiredOutputs.filter((name) => !fs.existsSync(path.join(outDir, name)));
if (missing.length > 0) {
  console.error(`wasm-bindgen did not produce ${missing.join(', ')} in ${outDir}`);
  process.exit(1);
}
