<p align="center">
  <img src="../frontend/public/brand-fork/emblem-256.webp" alt="ShadowBroker-C2 emblem" width="160" />
</p>

<h1 align="center">ShadowBroker-C2</h1>

<p align="center"><strong>A fork of ShadowBroker with air command and control (C2) ergonomics, features, and a Kubernetes-first deployment story.</strong></p>

---

## Upstream Credit

ShadowBroker is the work of [BigBodyCobain](https://github.com/BigBodyCobain) and its contributors. This fork exists because that project is good enough to be worth building on. Thank you for publishing it in the open under AGPL-3.0.

## Overview of ShadowBroker C2

This fork focuses on quality of life, UX and architecture improvements to ShadowBroker from the perspective of features that real world tactical and operational-level command, control, communications, computers, intelligence, surveillance, and reconnaissance (C4ISR) platforms have. The repo maintainer is a former [weapons director](https://en.wikipedia.org/wiki/Weapons_Director_Badge) who has used a variety of geospatial tools, and is bringing that flavor to enhance what ShadowBroker already does. He is also a contributor to the upstream project: fixes that start here are offered back to [BigBodyCobain/Shadowbroker](https://github.com/BigBodyCobain/Shadowbroker) as pull requests.

In practice these are some of the major areas of focus:

1. **Quality-of-life improvements and features inspired by real C2 platforms.** Track selection, sorting, highlighting, focusing, saving, measurement, and more
2. **Architectural improvements.** Performance tuning, memory efficiency, bug fixes, and optimizations
3. **Production deployment** Kubernetes and Helm as the primary deployment path, plus the tooling to build, lint and verify changes consistently, observability features, and eventually scaling for multiple users

## Roadmap

This is the roadmap for ShadowBroker-C2: its open issues and open pull requests, generated from GitHub.

### Open pull requests

- [#282](https://github.com/SRF-Audio/ShadowBroker-C2/pull/282) Add pinned static dataset loader with airports as reference (ready for review)
- [#284](https://github.com/SRF-Audio/ShadowBroker-C2/pull/284) Serve intel tags as a list from the live plane-alert-db source (ready for review)
- [#286](https://github.com/SRF-Audio/ShadowBroker-C2/pull/286) Add nautical, metric and imperial unit systems (ready for review)
- [#287](https://github.com/SRF-Audio/ShadowBroker-C2/pull/287) Zoom to and highlight tracks that match Intel Overlay data filters (ready for review)
- [#289](https://github.com/SRF-Audio/ShadowBroker-C2/pull/289) Build the privacy core wasm in CI and Docker instead of committing it (ready for review)
- [#290](https://github.com/SRF-Audio/ShadowBroker-C2/pull/290) Add shared track-kinematics module (ready for review)
- [#291](https://github.com/SRF-Audio/ShadowBroker-C2/pull/291) Keep the Meshtastic draft editable when the lane is blocked (ready for review)
- [#294](https://github.com/SRF-Audio/ShadowBroker-C2/pull/294) Take POTUS fleet identity from the backend, not frontend copies (ready for review)
- [#295](https://github.com/SRF-Audio/ShadowBroker-C2/pull/295) Group repeated Meshtastic messages and add chat scroll controls (ready for review)

### Epics

- [#20](https://github.com/SRF-Audio/ShadowBroker-C2/issues/20) Epic: redesign the Meshtastic flow with a state machine, message store and transport layer
- [#62](https://github.com/SRF-Audio/ShadowBroker-C2/issues/62) Umbrella: public government geospatial overlays
- [#66](https://github.com/SRF-Audio/ShadowBroker-C2/issues/66) Epic: deep cleanup and architecture optimization
- [#103](https://github.com/SRF-Audio/ShadowBroker-C2/issues/103) Epic: query, track and saved overlays

### Bugs

- [#19](https://github.com/SRF-Audio/ShadowBroker-C2/issues/19) Meshtastic input freezes with the draft stuck after a failed send
- [#40](https://github.com/SRF-Audio/ShadowBroker-C2/issues/40) Vessel and satellite tracks flicker and disappear between updates

### Research spikes

- [#45](https://github.com/SRF-Audio/ShadowBroker-C2/issues/45) Spike: hover versus pin-edit modal conflicts and tooltip placement
- [#63](https://github.com/SRF-Audio/ShadowBroker-C2/issues/63) Spike: NOTAM sources
- [#64](https://github.com/SRF-Audio/ShadowBroker-C2/issues/64) Spike: air routes source
- [#67](https://github.com/SRF-Audio/ShadowBroker-C2/issues/67) Spike: vector ENC soundings and depth
- [#78](https://github.com/SRF-Audio/ShadowBroker-C2/issues/78) Spike: radar coverage with terrain line-of-sight
- [#79](https://github.com/SRF-Audio/ShadowBroker-C2/issues/79) Spike: drone restriction zones and Remote ID
- [#104](https://github.com/SRF-Audio/ShadowBroker-C2/issues/104) Verify free-source history limits for aircraft and vessels
- [#167](https://github.com/SRF-Audio/ShadowBroker-C2/issues/167) Intel Tags on tracked aircraft are unexplained, unclickable and not filterable
- [#299](https://github.com/SRF-Audio/ShadowBroker-C2/issues/299) Spike: WebSDR receiver list and terms

### Data layers

- [#55](https://github.com/SRF-Audio/ShadowBroker-C2/issues/55) Static dataset loader for pinned open datasets
- [#56](https://github.com/SRF-Audio/ShadowBroker-C2/issues/56) Add an OpenSeaMap seamark overlay
- [#57](https://github.com/SRF-Audio/ShadowBroker-C2/issues/57) Add airports, runways, frequencies and ICAO codes
- [#58](https://github.com/SRF-Audio/ShadowBroker-C2/issues/58) Add air navaids
- [#60](https://github.com/SRF-Audio/ShadowBroker-C2/issues/60) Add airspace and MOAs
- [#61](https://github.com/SRF-Audio/ShadowBroker-C2/issues/61) Add ports with port data
- [#68](https://github.com/SRF-Audio/ShadowBroker-C2/issues/68) Add GNSS interference map derived from ADS-B
- [#69](https://github.com/SRF-Audio/ShadowBroker-C2/issues/69) Add KNMI radar as a second weather radar source
- [#70](https://github.com/SRF-Audio/ShadowBroker-C2/issues/70) Add offshore wind farms overlay
- [#71](https://github.com/SRF-Audio/ShadowBroker-C2/issues/71) Add subsea cables overlay
- [#72](https://github.com/SRF-Audio/ShadowBroker-C2/issues/72) Add cell tower and radio site overlay
- [#74](https://github.com/SRF-Audio/ShadowBroker-C2/issues/74) Add depth, time, link and backend filters to the earthquake layer
- [#76](https://github.com/SRF-Audio/ShadowBroker-C2/issues/76) Add lightning overlay
- [#77](https://github.com/SRF-Audio/ShadowBroker-C2/issues/77) Add radar site range rings
- [#119](https://github.com/SRF-Audio/ShadowBroker-C2/issues/119) Backfill from adsb.lol globe_history archives
- [#120](https://github.com/SRF-Audio/ShadowBroker-C2/issues/120) Global Fishing Watch port visits as an optional history source
- [#159](https://github.com/SRF-Audio/ShadowBroker-C2/issues/159) Resolve aircraft type, name and photo in the backend from an airframe database

### Deployment and tooling

- [#65](https://github.com/SRF-Audio/ShadowBroker-C2/issues/65) Production-ready published Helm chart and Argo CD example app
- [#113](https://github.com/SRF-Audio/ShadowBroker-C2/issues/113) Storage interface and optional PostgreSQL and PostGIS backend
- [#231](https://github.com/SRF-Audio/ShadowBroker-C2/issues/231) Epic: supply chain hardening for all images
- [#292](https://github.com/SRF-Audio/ShadowBroker-C2/issues/292) Clear the 155 lint warnings in the Meshtastic chat files
- [#293](https://github.com/SRF-Audio/ShadowBroker-C2/issues/293) Fix 31 React hook warnings in useMeshChatController

### Features and improvements

- [#9](https://github.com/SRF-Audio/ShadowBroker-C2/issues/9) Near Me: ignores the global distance unit, results are not clickable, and it is unclear what it searches
- [#11](https://github.com/SRF-Audio/ShadowBroker-C2/issues/11) Meshtastic chat views are out of time order, shuffle on refresh, and do not behave like a chat
- [#36](https://github.com/SRF-Audio/ShadowBroker-C2/issues/36) Spike: filter low-quality sources out of Near Me and GDELT results
- [#44](https://github.com/SRF-Audio/ShadowBroker-C2/issues/44) Profile and reduce frame drops with many tracks on screen
- [#46](https://github.com/SRF-Audio/ShadowBroker-C2/issues/46) Global unit system: nautical, metric and imperial
- [#47](https://github.com/SRF-Audio/ShadowBroker-C2/issues/47) Add a shared track-kinematics module
- [#49](https://github.com/SRF-Audio/ShadowBroker-C2/issues/49) Measurement line between primary and secondary: bearing and range
- [#50](https://github.com/SRF-Audio/ShadowBroker-C2/issues/50) Velocity vectors
- [#51](https://github.com/SRF-Audio/ShadowBroker-C2/issues/51) BRAA fields on the measurement line
- [#52](https://github.com/SRF-Audio/ShadowBroker-C2/issues/52) Magnetic bearing toggle
- [#53](https://github.com/SRF-Audio/ShadowBroker-C2/issues/53) Bullseye reference point and relative readouts
- [#54](https://github.com/SRF-Audio/ShadowBroker-C2/issues/54) Smooth satellite motion
- [#90](https://github.com/SRF-Audio/ShadowBroker-C2/issues/90) Track upstream 783: custom pin categories and drag and drop
- [#91](https://github.com/SRF-Audio/ShadowBroker-C2/issues/91) Track upstream 786: persist Meshtastic message history
- [#105](https://github.com/SRF-Audio/ShadowBroker-C2/issues/105) Field schema registry for aircraft and vessel layers
- [#106](https://github.com/SRF-Audio/ShadowBroker-C2/issues/106) Query AST, validation and evaluator over live layers
- [#107](https://github.com/SRF-Audio/ShadowBroker-C2/issues/107) Query API endpoints
- [#108](https://github.com/SRF-Audio/ShadowBroker-C2/issues/108) Basic filter builder panel with field discovery
- [#109](https://github.com/SRF-Audio/ShadowBroker-C2/issues/109) Typed query bar for advanced queries
- [#110](https://github.com/SRF-Audio/ShadowBroker-C2/issues/110) Query results as map overlay and ranked table
- [#111](https://github.com/SRF-Audio/ShadowBroker-C2/issues/111) Live-data charts: ranked bars and group-by distributions
- [#112](https://github.com/SRF-Audio/ShadowBroker-C2/issues/112) Saved queries and overlays with enable, disable, rename, delete
- [#114](https://github.com/SRF-Audio/ShadowBroker-C2/issues/114) Watch rules that log matching sightings
- [#115](https://github.com/SRF-Audio/ShadowBroker-C2/issues/115) Derive flights and legs from stored tracks
- [#116](https://github.com/SRF-Audio/ShadowBroker-C2/issues/116) Airport and port activity counts
- [#117](https://github.com/SRF-Audio/ShadowBroker-C2/issues/117) Time-series aggregation and chart views
- [#118](https://github.com/SRF-Audio/ShadowBroker-C2/issues/118) Retention and downsampling policy
- [#121](https://github.com/SRF-Audio/ShadowBroker-C2/issues/121) Route history overlay by date range
- [#158](https://github.com/SRF-Audio/ShadowBroker-C2/issues/158) Audit and move frontend data and magic values to the backend
- [#162](https://github.com/SRF-Audio/ShadowBroker-C2/issues/162) Build the privacy core wasm in CI and Docker instead of committing it
- [#168](https://github.com/SRF-Audio/ShadowBroker-C2/issues/168) Zoom to and highlight tracks that match Intel Overlay data filters
- [#172](https://github.com/SRF-Audio/ShadowBroker-C2/issues/172) Clear the 21 NewsFeed eslint warnings upstream
- [#195](https://github.com/SRF-Audio/ShadowBroker-C2/issues/195) Move Intel Data Filters into each layer as a sub-block of Data Layers
- [#196](https://github.com/SRF-Audio/ShadowBroker-C2/issues/196) Show a visual cue on a layer when a restrictive filter is active
- [#197](https://github.com/SRF-Audio/ShadowBroker-C2/issues/197) Add quick toggle and temporary solo filter that restores global filter state
- [#297](https://github.com/SRF-Audio/ShadowBroker-C2/issues/297) Serve the layer catalog from the backend
- [#298](https://github.com/SRF-Audio/ShadowBroker-C2/issues/298) Define typed record models for aircraft, vessels and satellites

<details>
<summary><h2>Work status</h2></summary>

Generated from GitHub by the Register workflow. The live version, with deployment and review detail, is the status page.

| Priority | Fork issue | Fork issue status | Fork PR status | Upstream issue | Upstream PR | Upstream PR status | Fork dependencies | Upstream dependencies |
|---|---|---|---|---|---|---|---|---|
| 1 | [#172](https://github.com/SRF-Audio/ShadowBroker-C2/issues/172) | open | [#154](https://github.com/SRF-Audio/ShadowBroker-C2/issues/154) merged | none | [#814](https://github.com/BigBodyCobain/Shadowbroker/issues/814) | approved | none | none |
| 2 | [#153](https://github.com/SRF-Audio/ShadowBroker-C2/issues/153) | closed | [#203](https://github.com/SRF-Audio/ShadowBroker-C2/issues/203) merged | none | [#821](https://github.com/BigBodyCobain/Shadowbroker/issues/821) | open | none | none |
| 3 | [#122](https://github.com/SRF-Audio/ShadowBroker-C2/issues/122) | closed | [#211](https://github.com/SRF-Audio/ShadowBroker-C2/issues/211) merged | none | [#824](https://github.com/BigBodyCobain/Shadowbroker/issues/824) | open | none | none |
| 4 | [#83](https://github.com/SRF-Audio/ShadowBroker-C2/issues/83) | closed | [#214](https://github.com/SRF-Audio/ShadowBroker-C2/issues/214) merged | none | [#822](https://github.com/BigBodyCobain/Shadowbroker/issues/822) | approved | none | none |
| 5 | [#82](https://github.com/SRF-Audio/ShadowBroker-C2/issues/82) | closed | [#215](https://github.com/SRF-Audio/ShadowBroker-C2/issues/215) merged | none | [#823](https://github.com/BigBodyCobain/Shadowbroker/issues/823) | open | none | none |
| 6 | [#40](https://github.com/SRF-Audio/ShadowBroker-C2/issues/40) | open | none | none | none | not opened | none | none |
| 7 | [#19](https://github.com/SRF-Audio/ShadowBroker-C2/issues/19) | open | none | none | none | not opened | none | none |
| 8 | [#11](https://github.com/SRF-Audio/ShadowBroker-C2/issues/11) | open | none | none | none | not opened | none | none |
| 9 | [#9](https://github.com/SRF-Audio/ShadowBroker-C2/issues/9) | open | none | none | none | not opened | none | none |
| 10 | [#44](https://github.com/SRF-Audio/ShadowBroker-C2/issues/44) | open | none | none | none | not opened | none | none |
| 11 | [#168](https://github.com/SRF-Audio/ShadowBroker-C2/issues/168) | open | [#287](https://github.com/SRF-Audio/ShadowBroker-C2/issues/287) open | none | none | not opened | none | none |
| 12 | [#167](https://github.com/SRF-Audio/ShadowBroker-C2/issues/167) | open | none | none | none | not opened | none | none |
| 13 | [#162](https://github.com/SRF-Audio/ShadowBroker-C2/issues/162) | open | [#289](https://github.com/SRF-Audio/ShadowBroker-C2/issues/289) open | none | none | not opened | none | none |
| 14 | [#159](https://github.com/SRF-Audio/ShadowBroker-C2/issues/159) | open | none | none | none | not opened | none | none |
| 15 | [#158](https://github.com/SRF-Audio/ShadowBroker-C2/issues/158) | open | none | none | none | not opened | none | none |
| 16 | [#46](https://github.com/SRF-Audio/ShadowBroker-C2/issues/46) | open | [#286](https://github.com/SRF-Audio/ShadowBroker-C2/issues/286) open | none | none | not opened | none | none |
| 17 | [#47](https://github.com/SRF-Audio/ShadowBroker-C2/issues/47) | open | [#290](https://github.com/SRF-Audio/ShadowBroker-C2/issues/290) open | none | none | not opened | none | none |
| 18 | [#55](https://github.com/SRF-Audio/ShadowBroker-C2/issues/55) | open | [#282](https://github.com/SRF-Audio/ShadowBroker-C2/issues/282) open | none | none | not opened | none | none |
| 19 | [#105](https://github.com/SRF-Audio/ShadowBroker-C2/issues/105) | open | [#288](https://github.com/SRF-Audio/ShadowBroker-C2/issues/288) closed | none | none | not opened | [#298](https://github.com/SRF-Audio/ShadowBroker-C2/issues/298) | none |
| 20 | [#48](https://github.com/SRF-Audio/ShadowBroker-C2/issues/48) | closed | [#285](https://github.com/SRF-Audio/ShadowBroker-C2/issues/285) merged | none | none | not opened | none | none |
| 21 | [#49](https://github.com/SRF-Audio/ShadowBroker-C2/issues/49) | open | none | none | none | not opened | [#47](https://github.com/SRF-Audio/ShadowBroker-C2/issues/47), [#48](https://github.com/SRF-Audio/ShadowBroker-C2/issues/48) | none |
| 22 | [#50](https://github.com/SRF-Audio/ShadowBroker-C2/issues/50) | open | none | none | none | not opened | [#47](https://github.com/SRF-Audio/ShadowBroker-C2/issues/47) | none |
| 23 | [#51](https://github.com/SRF-Audio/ShadowBroker-C2/issues/51) | open | none | none | none | not opened | [#47](https://github.com/SRF-Audio/ShadowBroker-C2/issues/47), [#49](https://github.com/SRF-Audio/ShadowBroker-C2/issues/49) | none |
| 24 | [#52](https://github.com/SRF-Audio/ShadowBroker-C2/issues/52) | open | none | none | none | not opened | [#51](https://github.com/SRF-Audio/ShadowBroker-C2/issues/51) | none |
| 25 | [#53](https://github.com/SRF-Audio/ShadowBroker-C2/issues/53) | open | none | none | none | not opened | [#47](https://github.com/SRF-Audio/ShadowBroker-C2/issues/47), [#49](https://github.com/SRF-Audio/ShadowBroker-C2/issues/49) | none |
| 26 | [#54](https://github.com/SRF-Audio/ShadowBroker-C2/issues/54) | open | none | none | none | not opened | none | none |
| 27 | [#106](https://github.com/SRF-Audio/ShadowBroker-C2/issues/106) | open | none | none | none | not opened | [#105](https://github.com/SRF-Audio/ShadowBroker-C2/issues/105) | none |
| 28 | [#107](https://github.com/SRF-Audio/ShadowBroker-C2/issues/107) | open | none | none | none | not opened | [#106](https://github.com/SRF-Audio/ShadowBroker-C2/issues/106) | none |
| 29 | [#108](https://github.com/SRF-Audio/ShadowBroker-C2/issues/108) | open | none | none | none | not opened | [#107](https://github.com/SRF-Audio/ShadowBroker-C2/issues/107) | none |
| 30 | [#109](https://github.com/SRF-Audio/ShadowBroker-C2/issues/109) | open | none | none | none | not opened | [#106](https://github.com/SRF-Audio/ShadowBroker-C2/issues/106) | none |
| 31 | [#110](https://github.com/SRF-Audio/ShadowBroker-C2/issues/110) | open | none | none | none | not opened | [#107](https://github.com/SRF-Audio/ShadowBroker-C2/issues/107) | none |
| 32 | [#111](https://github.com/SRF-Audio/ShadowBroker-C2/issues/111) | open | none | none | none | not opened | [#107](https://github.com/SRF-Audio/ShadowBroker-C2/issues/107) | none |
| 33 | [#112](https://github.com/SRF-Audio/ShadowBroker-C2/issues/112) | open | none | none | none | not opened | [#110](https://github.com/SRF-Audio/ShadowBroker-C2/issues/110) | none |
| 34 | [#104](https://github.com/SRF-Audio/ShadowBroker-C2/issues/104) | open | none | none | none | not opened | none | none |
| 35 | [#45](https://github.com/SRF-Audio/ShadowBroker-C2/issues/45) | open | none | none | none | not opened | none | none |
| 36 | [#36](https://github.com/SRF-Audio/ShadowBroker-C2/issues/36) | open | none | none | none | not opened | none | none |
| 37 | [#56](https://github.com/SRF-Audio/ShadowBroker-C2/issues/56) | open | none | none | none | not opened | [#297](https://github.com/SRF-Audio/ShadowBroker-C2/issues/297) | none |
| 38 | [#57](https://github.com/SRF-Audio/ShadowBroker-C2/issues/57) | open | none | none | none | not opened | [#297](https://github.com/SRF-Audio/ShadowBroker-C2/issues/297) | none |
| 39 | [#58](https://github.com/SRF-Audio/ShadowBroker-C2/issues/58) | open | none | none | none | not opened | [#297](https://github.com/SRF-Audio/ShadowBroker-C2/issues/297) | none |
| 41 | [#60](https://github.com/SRF-Audio/ShadowBroker-C2/issues/60) | open | none | none | none | not opened | none | none |
| 42 | [#61](https://github.com/SRF-Audio/ShadowBroker-C2/issues/61) | open | none | none | none | not opened | [#297](https://github.com/SRF-Audio/ShadowBroker-C2/issues/297) | none |
| 43 | [#68](https://github.com/SRF-Audio/ShadowBroker-C2/issues/68) | open | none | none | none | not opened | none | none |
| 44 | [#69](https://github.com/SRF-Audio/ShadowBroker-C2/issues/69) | open | none | none | none | not opened | none | none |
| 45 | [#70](https://github.com/SRF-Audio/ShadowBroker-C2/issues/70) | open | none | none | none | not opened | [#297](https://github.com/SRF-Audio/ShadowBroker-C2/issues/297) | none |
| 46 | [#71](https://github.com/SRF-Audio/ShadowBroker-C2/issues/71) | open | none | none | none | not opened | none | none |
| 47 | [#72](https://github.com/SRF-Audio/ShadowBroker-C2/issues/72) | open | none | none | none | not opened | [#297](https://github.com/SRF-Audio/ShadowBroker-C2/issues/297) | none |
| 49 | [#74](https://github.com/SRF-Audio/ShadowBroker-C2/issues/74) | open | none | none | none | not opened | none | none |
| 51 | [#76](https://github.com/SRF-Audio/ShadowBroker-C2/issues/76) | open | none | none | none | not opened | [#297](https://github.com/SRF-Audio/ShadowBroker-C2/issues/297) | none |
| 52 | [#77](https://github.com/SRF-Audio/ShadowBroker-C2/issues/77) | open | none | none | none | not opened | [#297](https://github.com/SRF-Audio/ShadowBroker-C2/issues/297) | none |
| 53 | [#90](https://github.com/SRF-Audio/ShadowBroker-C2/issues/90) | open | none | none | none | not opened | none | none |
| 54 | [#91](https://github.com/SRF-Audio/ShadowBroker-C2/issues/91) | open | none | none | none | not opened | none | none |
| 55 | [#113](https://github.com/SRF-Audio/ShadowBroker-C2/issues/113) | open | none | none | none | not opened | [#298](https://github.com/SRF-Audio/ShadowBroker-C2/issues/298) | none |
| 56 | [#114](https://github.com/SRF-Audio/ShadowBroker-C2/issues/114) | open | none | none | none | not opened | none | none |
| 57 | [#115](https://github.com/SRF-Audio/ShadowBroker-C2/issues/115) | open | none | none | none | not opened | none | none |
| 58 | [#116](https://github.com/SRF-Audio/ShadowBroker-C2/issues/116) | open | none | none | none | not opened | none | none |
| 59 | [#117](https://github.com/SRF-Audio/ShadowBroker-C2/issues/117) | open | none | none | none | not opened | none | none |
| 60 | [#118](https://github.com/SRF-Audio/ShadowBroker-C2/issues/118) | open | none | none | none | not opened | none | none |
| 61 | [#119](https://github.com/SRF-Audio/ShadowBroker-C2/issues/119) | open | none | none | none | not opened | none | none |
| 62 | [#120](https://github.com/SRF-Audio/ShadowBroker-C2/issues/120) | open | none | none | none | not opened | none | none |
| 63 | [#121](https://github.com/SRF-Audio/ShadowBroker-C2/issues/121) | open | none | none | none | not opened | none | none |
| 64 | [#63](https://github.com/SRF-Audio/ShadowBroker-C2/issues/63) | open | none | none | none | not opened | none | none |
| 65 | [#64](https://github.com/SRF-Audio/ShadowBroker-C2/issues/64) | open | none | none | none | not opened | none | none |
| 66 | [#67](https://github.com/SRF-Audio/ShadowBroker-C2/issues/67) | open | none | none | none | not opened | none | none |
| 67 | [#78](https://github.com/SRF-Audio/ShadowBroker-C2/issues/78) | open | none | none | none | not opened | none | none |
| 68 | [#79](https://github.com/SRF-Audio/ShadowBroker-C2/issues/79) | open | none | none | none | not opened | none | none |
| 69 | [#195](https://github.com/SRF-Audio/ShadowBroker-C2/issues/195) | open | none | none | none | not opened | none | none |
| 70 | [#196](https://github.com/SRF-Audio/ShadowBroker-C2/issues/196) | open | none | none | none | not opened | [#195](https://github.com/SRF-Audio/ShadowBroker-C2/issues/195), [#298](https://github.com/SRF-Audio/ShadowBroker-C2/issues/298) | none |
| 71 | [#197](https://github.com/SRF-Audio/ShadowBroker-C2/issues/197) | open | none | none | none | not opened | [#195](https://github.com/SRF-Audio/ShadowBroker-C2/issues/195) | none |
| 72 | [#231](https://github.com/SRF-Audio/ShadowBroker-C2/issues/231) | open | none | none | none | not opened | none | none |
|  | [#297](https://github.com/SRF-Audio/ShadowBroker-C2/issues/297) | open | none | none | none | not opened | none | none |
|  | [#298](https://github.com/SRF-Audio/ShadowBroker-C2/issues/298) | open | none | none | none | not opened | none | none |
|  | [#12](https://github.com/SRF-Audio/ShadowBroker-C2/issues/12) | closed | [#29](https://github.com/SRF-Audio/ShadowBroker-C2/issues/29) merged | none | [#795](https://github.com/BigBodyCobain/Shadowbroker/issues/795) | changes requested | none | none |
|  | none | none | none | none | [#798](https://github.com/BigBodyCobain/Shadowbroker/issues/798) | changes requested | none | none |
|  | none | none | none | [#789](https://github.com/BigBodyCobain/Shadowbroker/issues/789) | [#799](https://github.com/BigBodyCobain/Shadowbroker/issues/799) | changes requested | none | none |
|  | none | none | none | none | [#800](https://github.com/BigBodyCobain/Shadowbroker/issues/800) | changes requested | none | none |
|  | [#124](https://github.com/SRF-Audio/ShadowBroker-C2/issues/124) | closed | [#126](https://github.com/SRF-Audio/ShadowBroker-C2/issues/126) merged | none | [#807](https://github.com/BigBodyCobain/Shadowbroker/issues/807) | open | none | none |
|  | [#92](https://github.com/SRF-Audio/ShadowBroker-C2/issues/92) | closed | [#133](https://github.com/SRF-Audio/ShadowBroker-C2/issues/133) merged | none | [#808](https://github.com/BigBodyCobain/Shadowbroker/issues/808) | open | none | none |
|  | [#128](https://github.com/SRF-Audio/ShadowBroker-C2/issues/128) | closed | [#130](https://github.com/SRF-Audio/ShadowBroker-C2/issues/130) merged | none | [#809](https://github.com/BigBodyCobain/Shadowbroker/issues/809) | changes requested | none | none |
|  | [#143](https://github.com/SRF-Audio/ShadowBroker-C2/issues/143) | closed | [#146](https://github.com/SRF-Audio/ShadowBroker-C2/issues/146) merged | none | [#810](https://github.com/BigBodyCobain/Shadowbroker/issues/810) | open | none | none |
|  | [#150](https://github.com/SRF-Audio/ShadowBroker-C2/issues/150) | closed | [#212](https://github.com/SRF-Audio/ShadowBroker-C2/issues/212) closed | none | [#813](https://github.com/BigBodyCobain/Shadowbroker/issues/813) | approved | none | none |
|  | [#177](https://github.com/SRF-Audio/ShadowBroker-C2/issues/177) | closed | [#179](https://github.com/SRF-Audio/ShadowBroker-C2/issues/179) merged | none | [#815](https://github.com/BigBodyCobain/Shadowbroker/issues/815) | approved | none | none |
|  | [#180](https://github.com/SRF-Audio/ShadowBroker-C2/issues/180) | closed | [#182](https://github.com/SRF-Audio/ShadowBroker-C2/issues/182) merged | none | [#816](https://github.com/BigBodyCobain/Shadowbroker/issues/816) | draft | none | none |
|  | [#43](https://github.com/SRF-Audio/ShadowBroker-C2/issues/43) | closed | [#176](https://github.com/SRF-Audio/ShadowBroker-C2/issues/176) merged | none | [#817](https://github.com/BigBodyCobain/Shadowbroker/issues/817) | approved | none | none |
|  | [#178](https://github.com/SRF-Audio/ShadowBroker-C2/issues/178) | closed | [#181](https://github.com/SRF-Audio/ShadowBroker-C2/issues/181) merged | none | [#818](https://github.com/BigBodyCobain/Shadowbroker/issues/818) | approved | none | none |
|  | [#248](https://github.com/SRF-Audio/ShadowBroker-C2/issues/248) | closed | [#249](https://github.com/SRF-Audio/ShadowBroker-C2/issues/249) merged | none | [#833](https://github.com/BigBodyCobain/Shadowbroker/issues/833) | open | none | none |

</details>

<details>
<summary><h2>Features that differ from ShadowBroker</h2></summary>

This variant adds 98 changes, 7 of which are integrated upstream.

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
| Hover quick-view with type and ID | [#175](https://github.com/SRF-Audio/ShadowBroker-C2/pull/175) | [#42](https://github.com/SRF-Audio/ShadowBroker-C2/issues/42) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/72b21a7c8ab7e07770e30617e41f8a054ad4c99c...9c6641c0b5fabe111d74c9694703c3382ecaaeec) | Fork only |
| Show SHADOWBROKER C2 and AIR CONTROL OSINT FORK in the header | [#270](https://github.com/SRF-Audio/ShadowBroker-C2/pull/270) | [#264](https://github.com/SRF-Audio/ShadowBroker-C2/issues/264) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/dae9c2ffa9afd8cdf7f1c659e70373e0bf49a8b7...0086c8f9b5f8e3bd54044d8ed83d947743890f05) | Fork only |
| Use the new emblem as the fork logo | [#268](https://github.com/SRF-Audio/ShadowBroker-C2/pull/268) | [#265](https://github.com/SRF-Audio/ShadowBroker-C2/issues/265) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/353c8db8c480a7ce0050239f1fb8355b3ace73e0...95308396a6e0496911e4c988e9083a993a58cf0c) | Fork only |
| Add primary and secondary track selection | [#285](https://github.com/SRF-Audio/ShadowBroker-C2/pull/285) | [#48](https://github.com/SRF-Audio/ShadowBroker-C2/issues/48) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/3f4ca05eba5a99f03d8f24eb5663008e4a42adb0...e50397eac64a3741c742ea2236f02d2919a0435e) | Fork only |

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
| Helm chart takes credentials from optional Secrets by reference | [#176](https://github.com/SRF-Audio/ShadowBroker-C2/pull/176) | [#43](https://github.com/SRF-Audio/ShadowBroker-C2/issues/43) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/72b7147bdf3456165c3e703fbca16428d1022a23...8553baa265013eaa72306d2cb3dcbd37246b1c90) | [Upstream PR #817](https://github.com/BigBodyCobain/Shadowbroker/pull/817) open |
| Check live Mode B status before showing the SAR mode chooser | [#179](https://github.com/SRF-Audio/ShadowBroker-C2/pull/179) | [#177](https://github.com/SRF-Audio/ShadowBroker-C2/issues/177) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/01ee2ff67527ad5552825eab0506a35f9c277701...30112cd183fd6feba34441363b7189aee8c61ea7) | [Upstream PR #815](https://github.com/BigBodyCobain/Shadowbroker/pull/815) open |
| Keep tracked aircraft labels visible over cluster bubbles | [#181](https://github.com/SRF-Audio/ShadowBroker-C2/pull/181) | [#178](https://github.com/SRF-Audio/ShadowBroker-C2/issues/178) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/ad15ecd867cd3dc5f7c8f1a2da534d18d93e0268...853631ad2d7e2c0ba726ce5d2e3062aeff3cff63) | [Upstream PR #818](https://github.com/BigBodyCobain/Shadowbroker/pull/818) open |
| Airline name comes from the backend, not a frontend table | [#182](https://github.com/SRF-Audio/ShadowBroker-C2/pull/182) | [#180](https://github.com/SRF-Audio/ShadowBroker-C2/issues/180) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/ecd65366dc650329067b28d26a237fda7413d6cd...2d03298c8638941d1daea9b8bbec694e1e653d10) | [Upstream PR #816](https://github.com/BigBodyCobain/Shadowbroker/pull/816) open |
| Fixed-wing types are no longer classified as helicopters | [#203](https://github.com/SRF-Audio/ShadowBroker-C2/pull/203) | [#153](https://github.com/SRF-Audio/ShadowBroker-C2/issues/153) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/31767d2d7b80baefeb82702f2b7ed865d60537dd...3b48d978262b66c82072a846db7fa7d9d9dda849) | [Upstream PR #821](https://github.com/BigBodyCobain/Shadowbroker/pull/821) open |
| Civil flights no longer publish the registration as country | [#208](https://github.com/SRF-Audio/ShadowBroker-C2/pull/208) | [#122](https://github.com/SRF-Audio/ShadowBroker-C2/issues/122) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/05105ddf824186a2e6f4371b2208f538a30b2fb7...ccfb23b14c2f5e0956ff3ed925a4b504a04095b4) | Branch ready, not yet opened: [`fix/aircraft-country-upstream`](https://github.com/SRF-Audio/ShadowBroker-C2/compare/upstream-main...fix/aircraft-country-upstream) |
| Civil flights show the real country from the ICAO address block | [#211](https://github.com/SRF-Audio/ShadowBroker-C2/pull/211) | [#122](https://github.com/SRF-Audio/ShadowBroker-C2/issues/122) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/38cd62d689c0e87ce88314937c62eaefabbd5af7...05b9aedc1af1982cacde3fb84459a0e3cf778c7e) | [Upstream PR #824](https://github.com/BigBodyCobain/Shadowbroker/pull/824) open |
| Telegram OSINT circle is clickable and its popup names the source | [#215](https://github.com/SRF-Audio/ShadowBroker-C2/pull/215) | [#82](https://github.com/SRF-Audio/ShadowBroker-C2/issues/82) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/4495c5914421dfa9f9637d31332db39bb882182c...248e3f93464ad29b0f75823b8b584f8043b8908c) | [Upstream PR #823](https://github.com/BigBodyCobain/Shadowbroker/pull/823) open |
| Keep Hawk and Tu-22M3 matching and add A330 MRTT tanker codes | [#213](https://github.com/SRF-Audio/ShadowBroker-C2/pull/213) | [#150](https://github.com/SRF-Audio/ShadowBroker-C2/issues/150) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/1f0526099260a6e56ab3ca6e9a4485beefed8c41...144d40f42a7e00363d02fb3155a42b15a1c843a6) | Fork only |
| Stop polling operator-only routes without an operator session | [#214](https://github.com/SRF-Audio/ShadowBroker-C2/pull/214) | [#83](https://github.com/SRF-Audio/ShadowBroker-C2/issues/83) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/0d2832c7514b512df0c2237c7f0b310dec992486...81f0e1df99531bf0d3d7a1cc32dcbf479416e7bf) | [Upstream PR #822](https://github.com/BigBodyCobain/Shadowbroker/pull/822) open |
| Create the output folder before saving upstream reviews | [#210](https://github.com/SRF-Audio/ShadowBroker-C2/pull/210) | [#209](https://github.com/SRF-Audio/ShadowBroker-C2/issues/209) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/64411744638430f22cdd04b13233bcec38ab84ba...9fa432aca9559a7e0df3444ea20c0a334b617747) | Fork only |
| Stop backend memory growth from flight trails | [#221](https://github.com/SRF-Audio/ShadowBroker-C2/pull/221) | [#218](https://github.com/SRF-Audio/ShadowBroker-C2/issues/218) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/ce4464c4e753d0aaf0af24f570554fa44999f444...0c45d9554e857c00bcac662b0211b0c042f72b39) | Fork only |
| Detect stale upstream change requests from the reviews endpoint | [#239](https://github.com/SRF-Audio/ShadowBroker-C2/pull/239) | [#238](https://github.com/SRF-Audio/ShadowBroker-C2/issues/238) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/adf2336310e643cfa3ba7ae0efde8eaec5823da5...9c1e522e1a58d1bc90feb0d0bb6df9fcdf91d277) | Fork only |
| Match README status entries on the upstream PR too | [#242](https://github.com/SRF-Audio/ShadowBroker-C2/pull/242) | [#241](https://github.com/SRF-Audio/ShadowBroker-C2/issues/241), [#243](https://github.com/SRF-Audio/ShadowBroker-C2/issues/243), [#244](https://github.com/SRF-Audio/ShadowBroker-C2/issues/244) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/9c1e522e1a58d1bc90feb0d0bb6df9fcdf91d277...ca0234480ae9ba509c84bc23eda1ff44d886029e) | Fork only |
| Add memory diagnostics to trace backend growth | [#247](https://github.com/SRF-Audio/ShadowBroker-C2/pull/247) | [#246](https://github.com/SRF-Audio/ShadowBroker-C2/issues/246) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/af02ac1905cae9f07c81bf4447a73a0f3511ecaa...b563edc4938db2ecdf3256f8ed7a38076459b479) | Fork only |
| Read upstream conflict and comment facts from REST for open PRs | [#257](https://github.com/SRF-Audio/ShadowBroker-C2/pull/257) | [#256](https://github.com/SRF-Audio/ShadowBroker-C2/issues/256) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/66c3fad3da6c5468d307554aa9d795fe8ee2b4a2...1ad906426e012a4a47f4a0388a36135b64721e1c) | Fork only |
| Show upstream merge conflicts and newer maintainer comments | [#253](https://github.com/SRF-Audio/ShadowBroker-C2/pull/253) | [#252](https://github.com/SRF-Audio/ShadowBroker-C2/issues/252) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/c40a86908127c2f7a2c7cbddf66a3675634ea4fc...6151d471fce5df915d898c5ec6950b8fddc26ddc) | Fork only |
| Keep Time Machine snapshots on disk instead of in memory | [#262](https://github.com/SRF-Audio/ShadowBroker-C2/pull/262) | [#261](https://github.com/SRF-Audio/ShadowBroker-C2/issues/261) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/ce4464c4e753d0aaf0af24f570554fa44999f444...702fcc88c679e56882d954d3200655f8ce3dbf40) | Fork only |
| Shrink the route and aircraft databases and stream the route download | [#274](https://github.com/SRF-Audio/ShadowBroker-C2/pull/274) | [#273](https://github.com/SRF-Audio/ShadowBroker-C2/issues/273) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/a37848d6e173b3db447026fb1fea9dd6e7615da0...046caaeca6eeb164c49a96799efc3c408d92c252) | Fork only |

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
| Start the Upstream PR workflow by hand only, after live verification | [#187](https://github.com/SRF-Audio/ShadowBroker-C2/pull/187) | none | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/1882dd4ebb499e941270f17f2b57c23760af36dc...869a121179b132c42599ce8a0742851a9e131b38) | Fork only |
| Add one-off status setup: project, priorities, dependencies | [#188](https://github.com/SRF-Audio/ShadowBroker-C2/pull/188) | none | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/1882dd4ebb499e941270f17f2b57c23760af36dc...4536d4c2ce012db0c524f173cce993c968b84146) | Fork only |
| Status setup drops the repository link step | [#189](https://github.com/SRF-Audio/ShadowBroker-C2/pull/189) | none | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/b6af3ac51be3d4e398226e4d134f1446c611e6af...4599dd2b7fa02ae0328d46888e870e848e4a2b5d) | Fork only |
| Let the Register workflow add the ignored status document | [#220](https://github.com/SRF-Audio/ShadowBroker-C2/pull/220) | [#219](https://github.com/SRF-Audio/ShadowBroker-C2/issues/219) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/677b936c9432d49d95fa2fcf6d19e5e20ebcf8a1...174e1791882248525f1d1c85f502f881dbe7ec87) | Fork only |
| Generate the fork register and work status on main after merge | [#217](https://github.com/SRF-Audio/ShadowBroker-C2/pull/217) | [#216](https://github.com/SRF-Audio/ShadowBroker-C2/issues/216) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/1f0526099260a6e56ab3ca6e9a4485beefed8c41...b879848f4f4637e638dd7e0a8d7f11fc1fde49de) | Fork only |
| Publish upstream reviews and status snapshot to a fetchable branch | [#207](https://github.com/SRF-Audio/ShadowBroker-C2/pull/207) | [#206](https://github.com/SRF-Audio/ShadowBroker-C2/issues/206) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/05105ddf824186a2e6f4371b2208f538a30b2fb7...447e477190ff2456b7237fd08fa6710744ecace1) | Fork only |
| Save upstream reviews as a readable artifact and show the review commit | [#205](https://github.com/SRF-Audio/ShadowBroker-C2/pull/205) | [#204](https://github.com/SRF-Audio/ShadowBroker-C2/issues/204) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/31767d2d7b80baefeb82702f2b7ed865d60537dd...d409531ddb300a92c28f8eae01a9653a44fe6f02) | Fork only |
| Make the status Next column follow upstream review state | [#202](https://github.com/SRF-Audio/ShadowBroker-C2/pull/202) | [#201](https://github.com/SRF-Audio/ShadowBroker-C2/issues/201) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/91e5b731f8eab814e50e7de51d262025c1cedbd2...66a593f4f1acb3b350e0d737db3924e1fb9377a8) | Fork only |
| Style the status page and show every open upstream PR | [#200](https://github.com/SRF-Audio/ShadowBroker-C2/pull/200) | [#199](https://github.com/SRF-Audio/ShadowBroker-C2/issues/199) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/08e9f0ca1040ea169a0e9cfdb0795bf2d387e9f3...91e5b731f8eab814e50e7de51d262025c1cedbd2) | Fork only |
| Fix the status image layout and smoke test it in CI | [#198](https://github.com/SRF-Audio/ShadowBroker-C2/pull/198) | none | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/7e6b595d3e1b52778dba3f413b44bb2056b013a0...9c60b325c864666e99ede216a1a170f354aade9d) | Fork only |
| Run the status service without gh, add its image and build | [#194](https://github.com/SRF-Audio/ShadowBroker-C2/pull/194) | none | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/ef640e8d7a1819cc278a03e2d4de96cf23d87909...baedaa4847fe6f3d2852e8e2c91a390151037552) | Fork only |
| Add the status snapshot builder, renderer and web server | [#193](https://github.com/SRF-Audio/ShadowBroker-C2/pull/193) | none | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/dbb522468c6998440d71b901db03818852180452...0007df694dd41f54e278c92105c4887ec3811270) | Fork only |
| Add status collectors and row assembly | [#192](https://github.com/SRF-Audio/ShadowBroker-C2/pull/192) | none | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/7eee3c231bf7343f13113cdb35af7a6eec24f4d7...352fb05f330830746525609d4205a241e74b2667) | Fork only |
| Add the status gate engine with fixture tests | [#190](https://github.com/SRF-Audio/ShadowBroker-C2/pull/190) | none | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/773284d029798bfd773cd7cfa88f5df4ac9e10b5...dcc96bb166ad6dedd0116afd79780ecada2f2ee2) | Fork only |
| Classify register entries from PR labels and reclassify once labelled | [#224](https://github.com/SRF-Audio/ShadowBroker-C2/pull/224) | [#223](https://github.com/SRF-Audio/ShadowBroker-C2/issues/223) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/7b06bb9afb45c360e83c3c202dd557d49f70ee78...8ad73b8a3d265ad0b059c90e31bf091df4649835) | Fork only |
| Resolve the upstream PR's fork issue from closing references | [#230](https://github.com/SRF-Audio/ShadowBroker-C2/pull/230) | [#229](https://github.com/SRF-Audio/ShadowBroker-C2/issues/229) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/f7894cf627fb36970491ec70fc4d6aa40015d05b...dd0bde4bdbf268ca501efe52e492178c560f89db) | Fork only |
| Pin the status image base by digest | [#234](https://github.com/SRF-Audio/ShadowBroker-C2/pull/234) | [#233](https://github.com/SRF-Audio/ShadowBroker-C2/issues/233) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/3bdd3e4ad185dfe1222065893f173c9783323833...5e21905c9fd447cb187ba7960d07c77d8432aaec) | Fork only |
| Skip the Prettier check for upstream README.md | [#251](https://github.com/SRF-Audio/ShadowBroker-C2/pull/251) | [#250](https://github.com/SRF-Audio/ShadowBroker-C2/issues/250) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/c40a86908127c2f7a2c7cbddf66a3675634ea4fc...d66504dce77240dffef0d20d43485a10d78030e0) | Fork only |
| Guard fork brand directory from upstream-bound branches | [#267](https://github.com/SRF-Audio/ShadowBroker-C2/pull/267) | [#266](https://github.com/SRF-Audio/ShadowBroker-C2/issues/266) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/353c8db8c480a7ce0050239f1fb8355b3ace73e0...b6ca8823453d662f12ac80155259c5e1e71d904d) | Fork only |

### Unclassified: the closed fork issue has no kind label

| Change | Fork | Issues | Based on upstream | Fork diff | Upstream status |
|---|---|---|---|---|---|
| Fix undercounted sizes in the memory report | [#263](https://github.com/SRF-Audio/ShadowBroker-C2/pull/263) | none | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/353c8db8c480a7ce0050239f1fb8355b3ace73e0...8b2ce6cc0c55968da2b7fbcc1bb54801fe4c360d) | Fork only |
| Restructure the README: roadmap first, collapsible tables, new emblem | [#271](https://github.com/SRF-Audio/ShadowBroker-C2/pull/271) | none | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/dae9c2ffa9afd8cdf7f1c659e70373e0bf49a8b7...3177fff17844b386071d37da765462e8ae0af3c0) | Fork only |
| Report short containers that hold a lot of data | [#275](https://github.com/SRF-Audio/ShadowBroker-C2/pull/275) | none | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/a37848d6e173b3db447026fb1fea9dd6e7615da0...71aeae4ea5a3d74042a37cec17c938480fc03fe0) | Fork only |
| Return freed heap memory to the OS every five minutes | [#277](https://github.com/SRF-Audio/ShadowBroker-C2/pull/277) | [#276](https://github.com/SRF-Audio/ShadowBroker-C2/issues/276) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/a37848d6e173b3db447026fb1fea9dd6e7615da0...370299eed641beef0660ab4d66035a32884f3aac) | Fork only |
| Keep vessel tracks on screen until they are genuinely stale | [#283](https://github.com/SRF-Audio/ShadowBroker-C2/pull/283) | none | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/ce4464c4e753d0aaf0af24f570554fa44999f444...8098de33ca4d45e18d141b30928d11ec83fb0983) | Fork only |
| Let Near Me search from the map centre or a chosen pin | [#281](https://github.com/SRF-Audio/ShadowBroker-C2/pull/281) | none | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/3f4ca05eba5a99f03d8f24eb5663008e4a42adb0...b78fa291fa279cbf1e426041a4cb8229fd9d7ee5) | Fork only |

</details>

<details>
<summary><h2>Merged into upstream</h2></summary>

| Change | Upstream PR | First in upstream | Fork | Fork diff |
|---|---|---|---|---|
| Pin popups, API list sizing and Meshtastic message age (upstream PR 790) | [#790](https://github.com/BigBodyCobain/Shadowbroker/pull/790) | `0.9.86` at [`048a62f`](https://github.com/BigBodyCobain/Shadowbroker/commit/048a62f1bbc7838e8b01fc13172f71e76fc7e0b3) | [`b407612`](https://github.com/SRF-Audio/ShadowBroker-C2/commit/b407612543d6bc4562d49983c6e38d59048617c1) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/270c69ad844e4956a069d8f782bc27aa1b2bbae7...8eb56fda31653629b8f2e00472052501a43c6acc) |
| Proxy PATCH requests through the catch-all API route | [#797](https://github.com/BigBodyCobain/Shadowbroker/pull/797) | `0.9.86` at [`55d765f`](https://github.com/BigBodyCobain/Shadowbroker/commit/55d765fd3f5978c738aae880bca5168d7ceeb899) | [#14](https://github.com/SRF-Audio/ShadowBroker-C2/pull/14) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/e14f6e83deffab595b04f2a942ad684e08edad7a...cf22ec70093edc59ff4d7faa7b1a37fda8c2938f) |
| Zoom to a local view when a custom pin is clicked | [#796](https://github.com/BigBodyCobain/Shadowbroker/pull/796) | `0.9.86` at [`ce4464c`](https://github.com/BigBodyCobain/Shadowbroker/commit/ce4464c4e753d0aaf0af24f570554fa44999f444) | [#15](https://github.com/SRF-Audio/ShadowBroker-C2/pull/15) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/a624342d36c3acd43f46beaa5a98067b403fc718...a792b7dd58cbf6a2bafa68a0d203ef7b81b32931) |
| Let Tools header tabs shrink so AI Intel is not clipped | [#792](https://github.com/BigBodyCobain/Shadowbroker/pull/792) | `0.9.86` at [`6412439`](https://github.com/BigBodyCobain/Shadowbroker/commit/6412439b681272376bc13df167e959b87fac0d13) | [#23](https://github.com/SRF-Audio/ShadowBroker-C2/pull/23) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/e14f6e83deffab595b04f2a942ad684e08edad7a...53ade78bd04df09c5ae3b3363fd9a7c44745906c) |
| Collapse the public mesh notice once acknowledged and remember it | [#793](https://github.com/BigBodyCobain/Shadowbroker/pull/793) | `0.9.86` at [`52bc2f6`](https://github.com/BigBodyCobain/Shadowbroker/commit/52bc2f6a3e8a9d71b776e02a58a1aa181a6ac690) | [#26](https://github.com/SRF-Audio/ShadowBroker-C2/pull/26) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/bebcefcc231a4fa550dce51acdb5ecd54a3dfd3d...0e2b666dac9343be03bdba0b3df130506d450fd0) |
| Release the Meshtastic send lock on every failure path | [#794](https://github.com/BigBodyCobain/Shadowbroker/pull/794) | `0.9.86` at [`83def26`](https://github.com/BigBodyCobain/Shadowbroker/commit/83def261170a6ce171464509ccb3bd51d7f523f3) | [#27](https://github.com/SRF-Audio/ShadowBroker-C2/pull/27) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/bebcefcc231a4fa550dce51acdb5ecd54a3dfd3d...f5cf3d11b2e5b223ddb04e4f197ecd7fe5defb22) |
| Replace orjson with msgspec after unfixed orjson advisories | [#812](https://github.com/BigBodyCobain/Shadowbroker/pull/812) | `0.9.86` at [`40e00ba`](https://github.com/BigBodyCobain/Shadowbroker/commit/40e00ba21e04b5c637422b7814e8a692b74e071f) | [#96](https://github.com/SRF-Audio/ShadowBroker-C2/pull/96) | [diff](https://github.com/SRF-Audio/ShadowBroker-C2/compare/252fa8f49e0466ebd5177d1d22ed7b3f015f2dd0...96b29a9a871ba5f3862486379998ef2368dcb546) |

</details>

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
