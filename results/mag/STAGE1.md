# STAGE 1 void checks (no magnitudes computed)

Plan SHA-256 verified: 3b3890f30b3723d6f7f98adf039b1204ea070f8c81ade35aad3c2550fe57c0c5

Runs with final attempt recorded: 37 of 37. Retries (name, rep): none

## Void conditions
1. All runs complete, exit 0, dumps complete (28 files each, layers 0-26 443 rows x 2048, layer 27 one row): PASS
   evidence: all 36 dump runs have layers 0-27; row counts as required; N0 has no dumps by design; graphs seen per run (non-warm-up numbers): {'BASE': (1, 1, 1), 'C0': (1, 1, 1), 'H1': (56, 1, 56), 'H2': (1, 1, 1), 'H3': (1, 1, 1), 'P2': (1, 1, 1), 'P3': (1, 1, 1), 'P5': (1, 1, 1), 'P6': (1, 1, 1), 'C1': (1, 1, 1), 'C4': (1, 1, 1), 'A1': (1, 1, 1), 'A2': (1, 1, 1), 'A3': (1, 1, 1), 'A4': (1, 1, 1), 'Z1': (1, 1, 1), 'Z2': (1, 1, 1), 'Z3': (1, 1, 1)}
2. Every run on GPU: PASS  []
3. Repeats byte-identical (dumps and hash logs) for every setting, C0 == BASE: PASS  []
4. N0 hash log equals BASE hash log: PASS  []
5. First differing layer: dumps (bitwise) equal hash logs for every variant: PASS  []
6. Planted, F09 and Z runs do not differ before their planted layer: PASS  []
7. No NaN/inf in BASE, C0, H1-H3: PASS  []
8. At least one of H1-H3 differs from BASE: PASS  per setting differs: {'H1': True, 'H2': True, 'H3': True}

## First differing layer L1 (bitwise from dumps; reference BASE; none = no differing bit)
- C0: L1 = none
- H1: L1 = 0
- H2: L1 = 0
- H3: L1 = 0
- P2: L1 = 5
- P3: L1 = 12
- P5: L1 = 23
- P6: L1 = 19
- C1: L1 = none
- C4: L1 = none
- A1: L1 = 14
- A2: L1 = 14
- A3: L1 = 14
- A4: L1 = 14
- Z1: L1 = 0
- Z2: L1 = 0
- Z3: L1 = 0

## Hashes
exe/dll SHA-256: {
 "ggml-base.dll": "367917e5d8d2a8dfd486eb6d7512a42f1e6667fa56dcb413d7edc42a0c4db299",
 "ggml-cpu.dll": "6dd8ece8faf9b03af89399387a33f6ed93399110902b32f33d112fe90d57562b",
 "ggml-cuda.dll": "194012a9ec4516e8aa832eacc03f529ba9357f7e370fc421e241ead084abfc6b",
 "ggml.dll": "72faa76303505b967781f887f20b053dc93fff9548e6240b9b359a3c85a3a3a0",
 "llama-common.dll": "a80d76c09bb1ab10f7404b7cde3738eef2916ddab08efe1cd954fba8a6a621f2",
 "llama-debug.exe": "7b46d0da95261a0b2e719219ac9e34b3e777df2047f2831a5d27af6f8e983719",
 "llama.dll": "2d6224adaf3e0155e2a52ea4dcf10e95eeec88f8a00838d01f4a7b6676f71520"
}
