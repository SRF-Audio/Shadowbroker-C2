# Node 24 LTS. Node 20 is EOL and never got the CVE-2026-111497 Brotli fix,
# which shipped in 24.22.1 (Node.js security release of 2026-10-21).
FROM public.ecr.aws/docker/library/node:24.23.0-alpine@sha256:c20202e30389495313c0525dea9595a486ff2b09dda6bdf40bf95706e2498a54 AS base

FROM public.ecr.aws/docker/library/node:24.23.0-bookworm-slim@sha256:f3690d9da7fcdea20facb2f14f08cbd0f6e442164d8b4bae44f11e850597b48f AS node-runtime

FROM --platform=$BUILDPLATFORM public.ecr.aws/docker/library/rust:1.100-bookworm@sha256:ee8a3230f0354f37138a93947f3e75893448215e160623e125340aa2da114b1d AS wasm
COPY --from=node-runtime /usr/local/bin/node /usr/local/bin/node
ENV CARGO_NET_GIT_FETCH_WITH_CLI=true
ENV CARGO_REGISTRIES_CRATES_IO_PROTOCOL=sparse
RUN rustup target add wasm32-unknown-unknown
WORKDIR /repo
COPY privacy-core/Cargo.lock privacy-core/Cargo.lock
RUN --mount=type=cache,target=/usr/local/cargo/registry \
    version="$(awk '$0 == "name = \"wasm-bindgen\"" { getline; gsub(/[^0-9.]/, "", $3); print $3 }' privacy-core/Cargo.lock)" \
    && test -n "$version" \
    && cargo install wasm-bindgen-cli --version "$version" --locked
COPY privacy-core privacy-core
COPY desktop-shell/tauri-skeleton/scripts/build-privacy.cjs desktop-shell/tauri-skeleton/scripts/build-privacy.cjs
COPY frontend/scripts/build-privacy-core-wasm.cjs frontend/scripts/privacy-core-wasm-paths.cjs frontend/scripts/
RUN --mount=type=cache,target=/usr/local/cargo/registry \
    --mount=type=cache,target=/usr/local/cargo/git \
    node frontend/scripts/build-privacy-core-wasm.cjs

FROM base AS deps
RUN apk add --no-cache libc6-compat
WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci

FROM base AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY frontend/ .
COPY --from=wasm /repo/frontend/src/mesh/privacyCoreWasm ./src/mesh/privacyCoreWasm
ENV NEXT_TELEMETRY_DISABLED=1
# NEXT_PUBLIC_* vars must exist at build time for Next.js to inline them.
# Default empty = auto-detect from browser hostname at runtime.
ARG NEXT_PUBLIC_API_URL=""
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
RUN npm run build

FROM base AS runner
WORKDIR /app
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1

RUN addgroup --system --gid 1001 nodejs
RUN adduser --system --uid 1001 nextjs

COPY --from=builder --chown=nextjs:nodejs /app/public ./public

RUN mkdir .next
RUN chown nextjs:nodejs .next

COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs

EXPOSE 3000
ENV PORT=3000
ENV HOSTNAME="0.0.0.0"

CMD ["node", "server.js"]
