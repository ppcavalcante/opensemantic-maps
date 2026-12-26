# Research 1: Node.js release lines and @types/node (2026-10-08)

Gathered by `sf-research` on 2026-10-08. That agent had no write tool, so the main agent wrote this file from its returned findings, and confirmed Q4's versions against the npm registry itself (last section). The decision this research serves: which Node.js release lines the JavaScript/TypeScript map covers. The Java analogue is java-map C4: every release still updated, plus the newest GA.

## Q1. Supported lines on 2026-10-08 and their end-of-life dates

| line | state on 2026-10-08 | end of life |
|---|---|---|
| 26.x | Current; Active LTS planned for 2026-10-28 | 2029-04-30 |
| 24.x "Krypton" | Active LTS; Maintenance planned for 2026-10-20 | 2028-04-30 |
| 22.x "Jod" | Maintenance LTS | 2027-04-30 |

The `schedule.json` rows are:
- v22: start 2024-04-24, lts 2024-10-29, maintenance 2025-10-21, end 2027-04-30
- v24: start 2025-05-06, lts 2025-10-28, maintenance 2026-10-20, end 2028-04-30
- v26: start 2026-05-05, lts 2026-10-28, maintenance 2027-10-20, end 2029-04-30

The README table rows are "22.x | Maintenance LTS | Jod", "24.x | Active LTS | Krypton" and "26.x | Current". The README also says "Dates are subject to change." Future dates are therefore planned, not fixed.

Sources (both fetched 2026-10-08):
- https://raw.githubusercontent.com/nodejs/Release/main/schedule.json
- https://github.com/nodejs/Release/blob/main/README.md

## Q2. The newest line

26.x. The first release, v26.0.0, is dated "2026-05-05"; the latest is v26.11.1, dated "2026-10-07". For comparison, the latest v24 is v24.21.0 (2026-09-07) and the latest v22 is v22.23.3 (2026-09-23).

Source: https://nodejs.org/dist/index.json, fetched 2026-10-08.

## Q3. Lines that reached end of life since 2025-10-08

- 20.x "Iron": end 2026-04-30. The last release is v20.20.2, 2026-03-24.
- 25.x: end 2026-06-01. The last release is v25.9.0, 2026-03-31.

23.x ended on 2025-06-01, before this window.

Sources: `schedule.json` and `nodejs.org/dist/index.json`, as above.

One note on the schedule: it lists v27 (start 2027-04-22, maintenance 2027-10-20, end 2030-04-30) with no `lts` field. A long life for an odd-numbered line suggests the release model changes from 27 onward. The Node.js blog was not checked for this. It does not affect the lines supported on 2026-10-08.

## Q4. @types/node per Node major

Yes: DefinitelyTyped publishes one `@types/node` major per Node major.
- The `DefinitelyTyped/types/node` root `package.json` has version "26.6.9999". It keeps the subfolders `v22` ("22.20.9999"), `v24` ("24.19.9999") and `v25`, and has no `v20` folder.
- The registry dist-tags are `"latest":"26.6.4"` and `"old-version":"22.20.5"`.

The latest published version of each line, read by the main agent with `npm view @types/node@<N> version` on 2026-10-08:

| line | latest @types/node |
|---|---|
| 22 | 22.20.5 |
| 24 | 24.19.1 |
| 25 | 25.9.9 |
| 26 | 26.6.4 |

Sources:
- https://registry.npmjs.org/-/package/@types/node/dist-tags
- the DefinitelyTyped repository, `types/node` on master
- `npm view` against registry.npmjs.org
