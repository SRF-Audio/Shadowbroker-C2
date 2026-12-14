<p align="center">
  <img src="../frontend/public/brand/sb-mark.webp" alt="ShadowBroker logo" width="96" />
</p>

<h1 align="center">ShadowBroker-C2</h1>

<p align="center"><strong>A fork of ShadowBroker with air command and control (C2) ergonomics, and a Kubernetes-first deployment story.</strong></p>

---

## Thank you, BigBodyCobain

ShadowBroker is the work of [BigBodyCobain](https://github.com/BigBodyCobain) and its contributors. The map, the data feeds, the mesh and radio tooling, and the agent channel all come from [BigBodyCobain/Shadowbroker](https://github.com/BigBodyCobain/Shadowbroker). This fork exists because that project is good enough to be worth building on. Thank you for publishing it in the open under AGPL-3.0.

## Why this fork exists

This fork focuses on quality of life improvements to ShadowBroker from the perspective of real world tactical and operational-level command, control, communications, computers, intelligence, surveillance, and reconnaissance (C4ISR) platforms. The repo maintainer is a former [weapons director](https://en.wikipedia.org/wiki/Weapons_Director_Badge) that has used a variety of geospatial tool features that enhance what ShadowBroker already does.

In practice that means two areas of work:

1. **Quality-of-life improvements drawn from real C2 platforms.** Small, practical interaction and display changes that make the picture faster to read and act on.
2. **Architectural improvements.** Kubernetes and Helm as the primary deployment path, plus the tooling to build, lint and verify changes consistently.

It is a personal project. It is not affiliated with or endorsed by the upstream project.

## Features that differ from ShadowBroker

This variant adds 50 changes, 7 of which are integrated upstream.

Compared against upstream `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444), the tip of `upstream-main`. The full fork diff is [upstream-main...main](https://github.com/SRF-Audio/ShadowBroker-C2/compare/upstream-main...main).

### Features

| Change | Fork | Issues | Based on upstream | Fork diff | Upstream status |
|---|---|---|---|---|---|
| Scale bar remembers the chosen distance unit | [`616677a`](https://github.com/SRF-Audio/ShadowBroker-C2/commit/616677ac1511097f0ae19826e1fa67060432b646) | [upstream #788](https://github.com/BigBodyCobain/Shadowbroker/issues/788) | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/e14f6e83deffab595b04f2a942ad684e08edad7a...c1cddca91649386d5ac402c2be6f30ef7c6cadf8) | [Upstream PR #798](https://github.com/BigBodyCobain/Shadowbroker/pull/798) open |
| Near Me is unit-aware, clickable and explicit about what it searched | [#30](https://github.com/SRF-Audio/ShadowBroker-C2/pull/30) | [#9](https://github.com/SRF-Audio/ShadowBroker-C2/issues/9) | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/bebcefcc231a4fa550dce51acdb5ecd54a3dfd3d...aece9abe30d0f1f0656a950cd8f488238af08f6b) | Fork only |
| Drag pins between AI Intel layers and the ungrouped list | [#31](https://github.com/SRF-Audio/ShadowBroker-C2/pull/31) | [#6](https://github.com/SRF-Audio/ShadowBroker-C2/issues/6) | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/bebcefcc231a4fa550dce51acdb5ecd54a3dfd3d...3c1dbb8c83767d885a4ae6bc45a883e8a985f3f1) | Fork only |
| Show non-text Meshtastic packets as labelled rows with a hide toggle | [#35](https://github.com/SRF-Audio/ShadowBroker-C2/pull/35) | [#12](https://github.com/SRF-Audio/ShadowBroker-C2/issues/12) | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/b0bece9f288ecab8da3b204f362804c441e84eac...8be033f553a1f15f0a269981031022a98e9e1d31) | Fork only |
| Show heading, speed and flight level beside the selected track with a labelled, high-contrast vector and range rings | [#132](https://github.com/SRF-Audio/ShadowBroker-C2/pull/132) | [#123](https://github.com/SRF-Audio/ShadowBroker-C2/issues/123) | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/c3ea394f493aa0a15209682fd303fdcf114bf147...9b3767fc99fc39276f1775b3b9ac7d4fedd2963c) | Fork only |
| Make all cluster layers clickable and add a PSK spot popup | [#138](https://github.com/SRF-Audio/ShadowBroker-C2/pull/138) | [#41](https://github.com/SRF-Audio/ShadowBroker-C2/issues/41) | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/c3ea394f493aa0a15209682fd303fdcf114bf147...1f5755beafd4f1f994da3c8733633141d5877f5a) | Fork only |
| Open a popup for internet outage markers | [#142](https://github.com/SRF-Audio/ShadowBroker-C2/pull/142) | [#141](https://github.com/SRF-Audio/ShadowBroker-C2/issues/141) | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/26ee3064ddfaa77352594d1a98cbd1f0d61dc492...36657af47062582084ac372bff06541f93ae74fe) | Fork only |
| Open popups for thermal hotspot and malware C2 markers | [#145](https://github.com/SRF-Audio/ShadowBroker-C2/pull/145) | [#141](https://github.com/SRF-Audio/ShadowBroker-C2/issues/141) | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/07db4be00d2067173de8e279b2e7abffdccf44ae...7252a7c485279c3c68923e99da9d8746cd2bae13) | Fork only |

### Fixes

| Change | Fork | Issues | Based on upstream | Fork diff | Upstream status |
|---|---|---|---|---|---|
| Meshtastic chat keeps the text box when replying directly | [`f1fff9c`](https://github.com/SRF-Audio/ShadowBroker-C2/commit/f1fff9cdec60b65e661a87a36723082f395d9467) | [upstream #789](https://github.com/BigBodyCobain/Shadowbroker/issues/789) | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/e14f6e83deffab595b04f2a942ad684e08edad7a...96bbeb0804b1aa5b7013aacc87531baa2a9e32cc) | [Upstream PR #799](https://github.com/BigBodyCobain/Shadowbroker/pull/799) open |
| Pinned popups and the AI Intel panel allow text selection and copying | [`3477a15`](https://github.com/SRF-Audio/ShadowBroker-C2/commit/3477a15b8e6440f34e5270d7e8ec9f062b111f80) | [upstream #787](https://github.com/BigBodyCobain/Shadowbroker/issues/787) | `0.9.86` at [`8eb56fd`](https://github.com/BigBodyCobain/Shadowbroker/commit/8eb56fda31653629b8f2e00472052501a43c6acc) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/8eb56fda31653629b8f2e00472052501a43c6acc...74d279d386840ab4343da7b22607c4d7cfd12bfb) | [Upstream PR #800](https://github.com/BigBodyCobain/Shadowbroker/pull/800) open |
| Fix squashed Meshtastic reply input beside the direct target chip | [#16](https://github.com/SRF-Audio/ShadowBroker-C2/pull/16) | none | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/96bbeb0804b1aa5b7013aacc87531baa2a9e32cc...7e6dd3942f3dfd91a84e5a8703ca7fbe40f521a5) | Fork only |
| Wrap unbroken Meshtastic payloads in the chat view | [#17](https://github.com/SRF-Audio/ShadowBroker-C2/pull/17) | none | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/a624342d36c3acd43f46beaa5a98067b403fc718...18a039c0bd3712490f2e53041dcffb09e60dc634) | Fork only |
| Remove unused imports flagged in page.tsx | [#18](https://github.com/SRF-Audio/ShadowBroker-C2/pull/18) | none | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/395614c6fee9ee861b00ff74d15f578ef18270f8...5355876ce52d57e8315f27759ae7f7d216cf379a) | Fork only |
| Sync the map pin popup when an AI Intel pin row is clicked | [#24](https://github.com/SRF-Audio/ShadowBroker-C2/pull/24) | [#21](https://github.com/SRF-Audio/ShadowBroker-C2/issues/21) | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/741f39d8fe712a1b893d50850441c0a6520bba44...aed24e9218c8b0b48308cba5cac6f84f9f279d17) | Fork only |
| Stop wheel events in pin popups from zooming the map | [#25](https://github.com/SRF-Audio/ShadowBroker-C2/pull/25) | [#7](https://github.com/SRF-Audio/ShadowBroker-C2/issues/7) | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/bebcefcc231a4fa550dce51acdb5ecd54a3dfd3d...d36ff4b5f59b2b5fd409f3490b0fb04598be24dc) | Fork only |
| Show Meshtastic chat in time order with stable rows | [#28](https://github.com/SRF-Audio/ShadowBroker-C2/pull/28) | [#11](https://github.com/SRF-Audio/ShadowBroker-C2/issues/11) | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/bebcefcc231a4fa550dce51acdb5ecd54a3dfd3d...e66e90e69cfd1a1411c8ec8b92701be3ef3e5c4b) | Fork only |
| Keep base64 and non-text Meshtastic payloads out of the chat feed | [#29](https://github.com/SRF-Audio/ShadowBroker-C2/pull/29) | [#12](https://github.com/SRF-Audio/ShadowBroker-C2/issues/12) | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/bebcefcc231a4fa550dce51acdb5ecd54a3dfd3d...511394a67b7a63b016bc7537f51e85f969608d71) | [Upstream PR #795](https://github.com/BigBodyCobain/Shadowbroker/pull/795) open |
| Reflect pin drag moves in the open pin modal and layer counts immediately | [#33](https://github.com/SRF-Audio/ShadowBroker-C2/pull/33) | [#6](https://github.com/SRF-Audio/ShadowBroker-C2/issues/6) | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/0a5ee42dc2bbcf4641e874e56a6ea855e35b3e8d...011a082b5583ca92538f21752bbc7384009d153d) | Fork only |
| Clear every eslint warning in MaplibreViewer with real types and dead code removal | [#37](https://github.com/SRF-Audio/ShadowBroker-C2/pull/37) | none | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/e14f6e83deffab595b04f2a942ad684e08edad7a...fd76f65689271265185ff08827b467148a6348c9) | Fork only |
| Dim non-selected tracks on selection instead of hiding them | [#81](https://github.com/SRF-Audio/ShadowBroker-C2/pull/81) | [#40](https://github.com/SRF-Audio/ShadowBroker-C2/issues/40) | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/98d8ed17bb661c9dd6c9a616714e9be9208087db...ec63dfcbe0ba593cc2500e3b29d5a3ac7da35085) | Fork only |
| Pick the nearest track within a per-layer hit radius and ring it on hover | [#86](https://github.com/SRF-Audio/ShadowBroker-C2/pull/86) | [#41](https://github.com/SRF-Audio/ShadowBroker-C2/issues/41) | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/0cae56ab77af927787f55617a8b7e4e7c16e137e...05aeb171805034dc37685a0ae40c0f345bc5d0b8) | Fork only |
| Clear eslint warnings outside MeshChat with real types, deps and dead code removal | [#88](https://github.com/SRF-Audio/ShadowBroker-C2/pull/88) | none | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/0cae56ab77af927787f55617a8b7e4e7c16e137e...1f3da1d002027d11197f7c9585d76991237dd064) | Fork only |
| Open the article link when a news headline has no map coordinates | [#98](https://github.com/SRF-Audio/ShadowBroker-C2/pull/98) | [#97](https://github.com/SRF-Audio/ShadowBroker-C2/issues/97) | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3...a44d9f3572c20ba5b9e097c5bb6de31c783fa45d) | Fork only |
| Keep map popups clear of HUD panels with a callout back to the track | [#101](https://github.com/SRF-Audio/ShadowBroker-C2/pull/101) | [#100](https://github.com/SRF-Audio/ShadowBroker-C2/issues/100) | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/f6a599ac7c9357e23f411fc10539376e3cca4b44...adb13cd6761b9482a62ae4ea842a220753cd1993) | Fork only |
| Switch selection in one click and clear only on a blank map click | [#99](https://github.com/SRF-Audio/ShadowBroker-C2/pull/99) | [#41](https://github.com/SRF-Audio/ShadowBroker-C2/issues/41) | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/64f1b4d046cf8103b682761c321c75a17b1b4529...66d6179457de2a414e7d658fc208dc196ccd92bf) | Fork only |
| Open the article link when a news headline has no map coordinates (upstream flow) | [#126](https://github.com/SRF-Audio/ShadowBroker-C2/pull/126) | [#124](https://github.com/SRF-Audio/ShadowBroker-C2/issues/124) | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3...63b570e40c9643d8d94f7666d71d7899565fadac) | [Upstream PR #807](https://github.com/BigBodyCobain/Shadowbroker/pull/807) open |
| Keep map popups clear of HUD panels with a callout to the track | [#130](https://github.com/SRF-Audio/ShadowBroker-C2/pull/130) | [#128](https://github.com/SRF-Audio/ShadowBroker-C2/issues/128) | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3...f82fc063aa1e1c0a7fc5e20e8be9c868956b149b) | [Upstream PR #809](https://github.com/BigBodyCobain/Shadowbroker/pull/809) open |
| Clear the four AIIntelPanel lint warnings upstream | [#133](https://github.com/SRF-Audio/ShadowBroker-C2/pull/133) | [#92](https://github.com/SRF-Audio/ShadowBroker-C2/issues/92) | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/39154af47a359382e945e5761f7047a8d70d6e8b...e10c4b2d3c15eba552b37ab2ca1d856cfccc7343) | [Upstream PR #808](https://github.com/BigBodyCobain/Shadowbroker/pull/808) open |
| Clear the 14 eslint warnings in MaplibreViewer | [#146](https://github.com/SRF-Audio/ShadowBroker-C2/pull/146) | [#143](https://github.com/SRF-Audio/ShadowBroker-C2/issues/143) | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/07db4be00d2067173de8e279b2e7abffdccf44ae...fa05841097219e73f21d6b9faebf541e3916c84e) | [Upstream PR #810](https://github.com/BigBodyCobain/Shadowbroker/pull/810) open |
| Popup HUD avoidance returns to place, sees the left panel and fits wide popups | [#156](https://github.com/SRF-Audio/ShadowBroker-C2/pull/156) | [#155](https://github.com/SRF-Audio/ShadowBroker-C2/issues/155) | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/734d613d8baaca8988586b70829a4275e65df3b7...720d17ff3be3b30bba10e36da98e73f136bc241e) | Fork only |
| Identify aircraft types from backend data so civil aircraft are not shown as E-3 AWACS | [#152](https://github.com/SRF-Audio/ShadowBroker-C2/pull/152) | none | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/6b62c0c43b467468b3e8e865488c8fb983577bce...ec0c3ecb86901877043ff7440177f1ee24be0fee) | [Upstream PR #813](https://github.com/BigBodyCobain/Shadowbroker/pull/813) open |
| Clear NewsFeed lint warnings | [#154](https://github.com/SRF-Audio/ShadowBroker-C2/pull/154) | [#172](https://github.com/SRF-Audio/ShadowBroker-C2/issues/172) | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/6b62c0c43b467468b3e8e865488c8fb983577bce...96b28af3f2691466ba1983292fbe5d979e75fd38) | [Upstream PR #814](https://github.com/BigBodyCobain/Shadowbroker/pull/814) open |
| Popup HUD avoidance re-measures when a HUD column scrolls | [#170](https://github.com/SRF-Audio/ShadowBroker-C2/pull/170) | [#169](https://github.com/SRF-Audio/ShadowBroker-C2/issues/169) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/93adccecb11b83894ab079b15a10da31c7fcb93c...4f4fd6716ee178c5423658b8b111d239013a9dcb) | Fork only |

### Tooling and architecture

| Change | Fork | Issues | Based on upstream | Fork diff | Upstream status |
|---|---|---|---|---|---|
| Pinned toolchain, Helm and Argo lint, Playwright evidence, no-comment hook | [#1](https://github.com/SRF-Audio/ShadowBroker-C2/pull/1) | none | `0.9.86` at [`270c69a`](https://github.com/BigBodyCobain/Shadowbroker/commit/270c69ad844e4956a069d8f782bc27aa1b2bbae7) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/270c69ad844e4956a069d8f782bc27aa1b2bbae7...bff787bcd09d1e9f5a6c5a4e6772497e0d3132bf) | Fork only |
| AGENTS.md standing rules | [#2](https://github.com/SRF-Audio/ShadowBroker-C2/pull/2) | none | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/d45b192efcc52df05eef4f424b75064ef27f4ad2...d9a83e5fca437af3c0d5cc577883fefffbce60a4) | Fork only |
| Tag published fork images and print ArgoCD pins | [#4](https://github.com/SRF-Audio/ShadowBroker-C2/pull/4) | none | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/505bc9c505b25877ef8906141bfe6359ac5dfe52...f5e59872e895059b8005caf64440fc50619d7419) | Fork only |
| Fork README register of changes against upstream | [#34](https://github.com/SRF-Audio/ShadowBroker-C2/pull/34) | none | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/b0bece9f288ecab8da3b204f362804c441e84eac...ad6606a11458615e20f81b854f3d8dce7a8ccbfe) | Fork only |
| Fork to upstream PR flow with upstream-clean check and approval gate | [#89](https://github.com/SRF-Audio/ShadowBroker-C2/pull/89) | none | `0.9.86` at [`e14f6e8`](https://github.com/BigBodyCobain/Shadowbroker/commit/e14f6e83deffab595b04f2a942ad684e08edad7a) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/0cae56ab77af927787f55617a8b7e4e7c16e137e...045bfa2e89f8cb6c30c174e6fe14988c5107e679) | Fork only |
| Let the Upstream PR workflow add the register entry itself | [#125](https://github.com/SRF-Audio/ShadowBroker-C2/pull/125) | none | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/39154af47a359382e945e5761f7047a8d70d6e8b...8f478be1f92671ee39b9184dc3a10491ea5788d2) | Fork only |
| Let the Upstream PR workflow be started by hand and tolerate register gaps | [#139](https://github.com/SRF-Audio/ShadowBroker-C2/pull/139) | none | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/ac409d3d8f337666bcc3a976a4ecf21171c2f5c8...22c926b52ea19c618aec45093fdd731754037102) | Fork only |
| Run only the CI jobs a change needs | [#147](https://github.com/SRF-Audio/ShadowBroker-C2/pull/147) | none | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/07db4be00d2067173de8e279b2e7abffdccf44ae...97c6248d3bf1e37d9af10394330bb41e40072d98) | Fork only |
| Skip the generated privacy core wasm output in eslint | [#161](https://github.com/SRF-Audio/ShadowBroker-C2/pull/161) | none | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/2265f97e7ee08c71a3290d73b825886a2ac08632...3bb7a80f4ed9026628c930fe84e15a3f99cf74d7) | Fork only |
| Make pushes to main path-aware and serialise image publishing | [#164](https://github.com/SRF-Audio/ShadowBroker-C2/pull/164) | [#163](https://github.com/SRF-Audio/ShadowBroker-C2/issues/163) | `0.9.86` at [`2a3c13a`](https://github.com/BigBodyCobain/Shadowbroker/commit/2a3c13a80e2a42344c01e83bc6a5a3703fa26ee3) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/66fd9d7fddf78e343615e9152badd546ed4bd438...fd51c491c1976ae1eb459c52cc3d5578590068d4) | Fork only |

## Merged into upstream

| Change | Upstream PR | First in upstream | Fork | Fork diff |
|---|---|---|---|---|
| Pin popups, API list sizing and Meshtastic message age (upstream PR 790) | [#790](https://github.com/BigBodyCobain/Shadowbroker/pull/790) | `0.9.86` at [`048a62f`](https://github.com/BigBodyCobain/Shadowbroker/commit/048a62f1bbc7838e8b01fc13172f71e76fc7e0b3) | [`b407612`](https://github.com/SRF-Audio/ShadowBroker-C2/commit/b407612543d6bc4562d49983c6e38d59048617c1) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/270c69ad844e4956a069d8f782bc27aa1b2bbae7...8eb56fda31653629b8f2e00472052501a43c6acc) |
| Proxy PATCH requests through the catch-all API route | [#797](https://github.com/BigBodyCobain/Shadowbroker/pull/797) | `0.9.86` at [`55d765f`](https://github.com/BigBodyCobain/Shadowbroker/commit/55d765fd3f5978c738aae880bca5168d7ceeb899) | [#14](https://github.com/SRF-Audio/ShadowBroker-C2/pull/14) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/e14f6e83deffab595b04f2a942ad684e08edad7a...cf22ec70093edc59ff4d7faa7b1a37fda8c2938f) |
| Zoom to a local view when a custom pin is clicked | [#796](https://github.com/BigBodyCobain/Shadowbroker/pull/796) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [#15](https://github.com/SRF-Audio/ShadowBroker-C2/pull/15) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/a624342d36c3acd43f46beaa5a98067b403fc718...a792b7dd58cbf6a2bafa68a0d203ef7b81b32931) |
| Let Tools header tabs shrink so AI Intel is not clipped | [#792](https://github.com/BigBodyCobain/Shadowbroker/pull/792) | `0.9.86` at [`6412439`](https://github.com/BigBodyCobain/Shadowbroker/commit/6412439b681272376bc13df167e959b87fac0d13) | [#23](https://github.com/SRF-Audio/ShadowBroker-C2/pull/23) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/e14f6e83deffab595b04f2a942ad684e08edad7a...53ade78bd04df09c5ae3b3363fd9a7c44745906c) |
| Collapse the public mesh notice once acknowledged and remember it | [#793](https://github.com/BigBodyCobain/Shadowbroker/pull/793) | `0.9.86` at [`52bc2f6`](https://github.com/BigBodyCobain/Shadowbroker/commit/52bc2f6a3e8a9d71b776e02a58a1aa181a6ac690) | [#26](https://github.com/SRF-Audio/ShadowBroker-C2/pull/26) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/bebcefcc231a4fa550dce51acdb5ecd54a3dfd3d...0e2b666dac9343be03bdba0b3df130506d450fd0) |
| Release the Meshtastic send lock on every failure path | [#794](https://github.com/BigBodyCobain/Shadowbroker/pull/794) | `0.9.86` at [`83def26`](https://github.com/BigBodyCobain/Shadowbroker/commit/83def261170a6ce171464509ccb3bd51d7f523f3) | [#27](https://github.com/SRF-Audio/ShadowBroker-C2/pull/27) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/bebcefcc231a4fa550dce51acdb5ecd54a3dfd3d...f5cf3d11b2e5b223ddb04e4f197ecd7fe5defb22) |
| Replace orjson with msgspec after unfixed orjson advisories | [#812](https://github.com/BigBodyCobain/Shadowbroker/pull/812) | `0.9.86` at [`40e00ba`](https://github.com/BigBodyCobain/Shadowbroker/commit/40e00ba21e04b5c637422b7814e8a692b74e071f) | [#96](https://github.com/SRF-Audio/ShadowBroker-C2/pull/96) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/252fa8f49e0466ebd5177d1d22ed7b3f015f2dd0...96b29a9a871ba5f3862486379998ef2368dcb546) |

## Roadmap

These are plans, not features. None of them exist yet. Each is tracked as an issue, and every item is built small and upstream-clean so a PR to upstream can be attempted, even where it is expected to stay in the fork.

### Tracks and interaction

- Fix vessel and satellite flicker: [#40](https://github.com/SRF-Audio/ShadowBroker-C2/issues/40)
- Reliable first-click selection with a hover highlight: [#41](https://github.com/SRF-Audio/ShadowBroker-C2/issues/41)
- Hover quick-view showing type and ID, with a stacked list in clusters: [#42](https://github.com/SRF-Audio/ShadowBroker-C2/issues/42), [#45](https://github.com/SRF-Audio/ShadowBroker-C2/issues/45)
- Primary and secondary track selection: [#48](https://github.com/SRF-Audio/ShadowBroker-C2/issues/48)
- Measurement line with bearing and range, nautical miles and knots by default, selectable units: [#46](https://github.com/SRF-Audio/ShadowBroker-C2/issues/46), [#49](https://github.com/SRF-Audio/ShadowBroker-C2/issues/49)
- BRAA fields and magnetic bearing: [#51](https://github.com/SRF-Audio/ShadowBroker-C2/issues/51), [#52](https://github.com/SRF-Audio/ShadowBroker-C2/issues/52)
- Velocity vectors: [#50](https://github.com/SRF-Audio/ShadowBroker-C2/issues/50), [#47](https://github.com/SRF-Audio/ShadowBroker-C2/issues/47)
- Bullseye reference point and relative readouts: [#53](https://github.com/SRF-Audio/ShadowBroker-C2/issues/53)
- Better responsiveness on a crowded map and smoother satellite motion: [#44](https://github.com/SRF-Audio/ShadowBroker-C2/issues/44), [#54](https://github.com/SRF-Audio/ShadowBroker-C2/issues/54)

### Deployment

- Helm secrets by reference: [#43](https://github.com/SRF-Audio/ShadowBroker-C2/issues/43)
- Production-ready published Helm chart and Argo CD example: [#65](https://github.com/SRF-Audio/ShadowBroker-C2/issues/65)

### Data layers

- ICAO codes, airports, navaids, operator codes: [#55](https://github.com/SRF-Audio/ShadowBroker-C2/issues/55), [#57](https://github.com/SRF-Audio/ShadowBroker-C2/issues/57), [#58](https://github.com/SRF-Audio/ShadowBroker-C2/issues/58), [#59](https://github.com/SRF-Audio/ShadowBroker-C2/issues/59)
- Airspace and MOAs: [#60](https://github.com/SRF-Audio/ShadowBroker-C2/issues/60)
- Ports and maritime charts: [#61](https://github.com/SRF-Audio/ShadowBroker-C2/issues/61), [#56](https://github.com/SRF-Audio/ShadowBroker-C2/issues/56), [#67](https://github.com/SRF-Audio/ShadowBroker-C2/issues/67)
- Government geospatial sources: [#62](https://github.com/SRF-Audio/ShadowBroker-C2/issues/62)
- Environment and electromagnetic overlays: [#68](https://github.com/SRF-Audio/ShadowBroker-C2/issues/68), [#69](https://github.com/SRF-Audio/ShadowBroker-C2/issues/69), [#70](https://github.com/SRF-Audio/ShadowBroker-C2/issues/70), [#71](https://github.com/SRF-Audio/ShadowBroker-C2/issues/71), [#72](https://github.com/SRF-Audio/ShadowBroker-C2/issues/72), [#73](https://github.com/SRF-Audio/ShadowBroker-C2/issues/73), [#74](https://github.com/SRF-Audio/ShadowBroker-C2/issues/74), [#75](https://github.com/SRF-Audio/ShadowBroker-C2/issues/75), [#76](https://github.com/SRF-Audio/ShadowBroker-C2/issues/76), [#77](https://github.com/SRF-Audio/ShadowBroker-C2/issues/77)
- Research spikes: [#63](https://github.com/SRF-Audio/ShadowBroker-C2/issues/63), [#64](https://github.com/SRF-Audio/ShadowBroker-C2/issues/64), [#78](https://github.com/SRF-Audio/ShadowBroker-C2/issues/78), [#79](https://github.com/SRF-Audio/ShadowBroker-C2/issues/79)

### Later

- Deep cleanup and architecture optimization: [#66](https://github.com/SRF-Audio/ShadowBroker-C2/issues/66)

### Query, history and saved overlays

Starts after the cleanup above settles the data store and module boundaries. The verification spike and the first two query steps ([#104](https://github.com/SRF-Audio/ShadowBroker-C2/issues/104), [#105](https://github.com/SRF-Audio/ShadowBroker-C2/issues/105), [#106](https://github.com/SRF-Audio/ShadowBroker-C2/issues/106)) can start earlier.

- Epic: search, filter and aggregate any ingested property, view results as an overlay, table or chart, and keep saved overlays: [#103](https://github.com/SRF-Audio/ShadowBroker-C2/issues/103)
- Verify free-source history limits first: [#104](https://github.com/SRF-Audio/ShadowBroker-C2/issues/104)
- Field schema, query model and API: [#105](https://github.com/SRF-Audio/ShadowBroker-C2/issues/105), [#106](https://github.com/SRF-Audio/ShadowBroker-C2/issues/106), [#107](https://github.com/SRF-Audio/ShadowBroker-C2/issues/107)
- Filter builder, typed query bar, results and live charts: [#108](https://github.com/SRF-Audio/ShadowBroker-C2/issues/108), [#109](https://github.com/SRF-Audio/ShadowBroker-C2/issues/109), [#110](https://github.com/SRF-Audio/ShadowBroker-C2/issues/110), [#111](https://github.com/SRF-Audio/ShadowBroker-C2/issues/111)
- Saved overlays: [#112](https://github.com/SRF-Audio/ShadowBroker-C2/issues/112)
- Optional history on PostgreSQL with PostGIS, watch rules and retention: [#113](https://github.com/SRF-Audio/ShadowBroker-C2/issues/113), [#114](https://github.com/SRF-Audio/ShadowBroker-C2/issues/114), [#118](https://github.com/SRF-Audio/ShadowBroker-C2/issues/118)
- Flights, port and airport counts, time charts, route overlays: [#115](https://github.com/SRF-Audio/ShadowBroker-C2/issues/115), [#116](https://github.com/SRF-Audio/ShadowBroker-C2/issues/116), [#117](https://github.com/SRF-Audio/ShadowBroker-C2/issues/117), [#121](https://github.com/SRF-Audio/ShadowBroker-C2/issues/121)
- Archive backfill and optional Global Fishing Watch: [#119](https://github.com/SRF-Audio/ShadowBroker-C2/issues/119), [#120](https://github.com/SRF-Audio/ShadowBroker-C2/issues/120)
- Fix aircraft country showing the registration: [#122](https://github.com/SRF-Audio/ShadowBroker-C2/issues/122)

Where it makes sense, bug fixes will be offered back to upstream first.

## For everything else, go upstream

If your question is not about the changes above, please use the upstream project. That includes setup help, data sources and API keys, general feature requests, bug reports that also reproduce upstream, the website, and the community.

- Project: [BigBodyCobain/Shadowbroker](https://github.com/BigBodyCobain/Shadowbroker)
- Website: [shadowbroker.dev](https://shadowbroker.dev)
- Discord: [join the server](https://discord.gg/hTWprYS6gC)
- Discussions: [upstream forum](https://github.com/BigBodyCobain/Shadowbroker/discussions)
- Issues: [upstream issues](https://github.com/BigBodyCobain/Shadowbroker/issues)

The full upstream documentation is the [README.md](../README.md) at the root of this repository. It is kept as it arrives from upstream, so it describes ShadowBroker as a whole and does not describe this fork's changes.

Issues here are welcome only for things specific to this fork's changes.

## License

AGPL-3.0, the same as upstream. See [LICENSE](../LICENSE).
