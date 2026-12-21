import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";

const dir = new URL("./evidence/", import.meta.url).pathname;
const manifestName = "manifest.json";

function walk(base) {
  return readdirSync(base).flatMap((name) => {
    const full = join(base, name);
    return statSync(full).isDirectory() ? walk(full) : [full];
  });
}

const sha256 = (buffer) => createHash("sha256").update(buffer).digest("hex");

const files = walk(dir)
  .filter((file) => !file.endsWith(manifestName))
  .sort()
  .map((file) => {
    const bytes = readFileSync(file);
    return { path: relative(dir, file), bytes: bytes.length, sha256: sha256(bytes) };
  });

if (files.length === 0) {
  console.error("evidence: no artifacts found, refusing to write a manifest");
  process.exit(1);
}

const report = JSON.parse(readFileSync(join(dir, "report.json"), "utf8"));
const git = (...args) => execFileSync("git", args, { encoding: "utf8" }).trim();

const manifest = {
  generatedAt: new Date().toISOString(),
  commit: git("rev-parse", "HEAD"),
  dirty: git("status", "--porcelain").length > 0,
  baseUrl: process.env.BASE_URL || "http://127.0.0.1:3000",
  playwright: process.env.PLAYWRIGHT_VERSION || null,
  stats: report.stats,
  files,
  chain: sha256(files.map((f) => `${f.path}:${f.sha256}`).join("\n")),
};

writeFileSync(join(dir, manifestName), JSON.stringify(manifest, null, 2) + "\n");
console.log(`evidence: ${files.length} files, chain ${manifest.chain}`);
if (report.stats.unexpected > 0 || report.stats.expected === 0) process.exit(1);
