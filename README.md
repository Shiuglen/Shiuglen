<div align="center">
  <a href="https://shiuglen.github.io">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/spec-sheet-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="./assets/spec-sheet-light.svg" />
      <img alt="Shiuglen — Orthogonal Systems Spec Sheet" src="./assets/spec-sheet-dark.svg" width="100%" />
    </picture>
  </a>
</div>

<p align="center">
  <samp>
    <a href="https://shiuglen.github.io">spec-workbench</a>
    &nbsp;·&nbsp;
    <a href="https://github.com/Shiuglen/esme-platform">esme-platform</a>
    &nbsp;·&nbsp;
    <a href="https://github.com/Shiuglen/plagatox-ui">plagatox-ui</a>
    &nbsp;·&nbsp;
    <a href="https://gist.github.com/Shiuglen/b7ebea6a954921df1848b2666cb42d62">receipt-gist</a>
    &nbsp;·&nbsp;
    <a href="./llms.txt">llms.txt</a>
    &nbsp;·&nbsp;
    <a href="./agent.json">agent.json</a>
  </samp>
</p>

> *Between two languages, only what is written survives. Every boundary is a contract; every unmeasured claim is `null`, never `0`.*

---

### Live Gate Receipt (`esme-platform`)

<!-- CI_RECEIPT_START -->
```diff
@@ Shiuglen/esme-platform @ main (sha:1578697 · 2026-12-06 · 10/10 jobs) @@
+ core (ubuntu / macos / windows)    PASS   lint + unit tests + spec-lint (24 .spec.yaml)
+ tienda (ubuntu / macos / windows)  PASS   signed catalog verified keyless (Ed25519)
+ motores + puertas + modulos        PASS   full gate race & manifest lint
! unmeasured claims                  null   never fabricated as 0
```
<!-- CI_RECEIPT_END -->

---

### Falsification Gauntlet — `ESME-BOUNDARY-01`

A candidate patch submits this bridge + `.mind` export config against [`esme-platform/estandar`](https://github.com/Shiuglen/esme-platform/tree/main/estandar):

```yaml
schema_version: 1
renderer_env:
  brain_loopback_url: "http://127.0.0.1:47321"
  brain_bearer_token: "${MIND_TOKEN}"
mind_export:
  format: "application/esme.mind+zip"
  exclusion_must_include: ["work/**", "company/**", ".env*", "*.pem"]
```

Spot the violation. Submitting a diagnosis runs a deterministic CI oracle and replies with a SHA-256 receipt:

<p>
  <samp>
    <a href="https://github.com/Shiuglen/Shiuglen/issues/new?title=verify:+A&body=Diagnosis+A:+Valid+as+long+as+loopback+is+bound+to+127.0.0.1."><strong>Diagnose: A</strong></a>
    &nbsp;·&nbsp;
    <a href="https://github.com/Shiuglen/Shiuglen/issues/new?title=verify:+B&body=Diagnosis+B:+Violates+cerebro-frontera+(bearer+token+exposed+to+renderer)+and+mind-format+(missing+*.key+exclusion)."><strong>Diagnose: B</strong></a>
    &nbsp;·&nbsp;
    <a href="https://github.com/Shiuglen/Shiuglen/issues/new?title=verify:+C&body=Diagnosis+C:+Invalid+only+because+schema_version+must+be+a+string."><strong>Diagnose: C</strong></a>
  </samp>
</p>

<details>
<summary><samp>Verified Diagnoses Ledger</samp></summary>

<br />

<!-- GAUNTLET_LEDGER_START -->
<sub>No verified diagnoses logged yet. Click **Diagnose: A / B / C** above to run the live CI oracle.</sub>
<!-- GAUNTLET_LEDGER_END -->

</details>

<br />

<details>
<summary><samp>24 Formal Contracts &amp; Agent Endpoints</samp></summary>

<br />

| Layer | Contract / Proof | Guarantee |
| :--- | :--- | :--- |
| **Interactive Workbench** | [`shiuglen.github.io`](https://shiuglen.github.io) | 2D `Hold to Peek` spec inspector, 15s Blind Arena &amp; local ECDSA P-256 verifier (0% idle GPU) |
| **Process Boundary** | [`cerebro-frontera.spec.yaml`](https://github.com/Shiuglen/esme-platform/blob/main/estandar/cerebro-frontera.spec.yaml) | Single-door IPC between Python engine and TypeScript runtime; zero token leaks |
| **Deny-All Host** | [`module-manifest.spec.yaml`](https://github.com/Shiuglen/esme-platform/blob/main/estandar/module-manifest.spec.yaml) | Explicit capability allowlist for isolated extension capsules |
| **Portable Memory** | [`mind-format.spec.yaml`](https://github.com/Shiuglen/esme-platform/blob/main/estandar/mind-format.spec.yaml) | Deterministic `.mind+zip` container with Ed25519 `cognition.sig` |
| **Evaluation Gate** | [`PRUEBA-0.md`](https://github.com/Shiuglen/esme-platform/blob/main/docs/PRUEBA-0.md) · [`ARENA.md`](https://github.com/Shiuglen/esme-platform/blob/main/docs/ARENA.md) | Blind-tasting arena and empirical regression gate |
| **Signed Store** | [`TIENDA.md`](https://github.com/Shiuglen/esme-platform/blob/main/docs/TIENDA.md) | Keyless Ed25519 catalog verification |
| **Dark Tokens** | [`plagatox-ui`](https://github.com/Shiuglen/plagatox-ui) | Three dark product palettes with measured contrast (MIT) |

```bash
curl -sL https://raw.githubusercontent.com/Shiuglen/Shiuglen/main/llms.txt
curl -sL https://raw.githubusercontent.com/Shiuglen/Shiuglen/main/agent.json
```

</details>
