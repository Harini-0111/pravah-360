# PRAVAH360 | Independent Bibliographic & DOI Verification Report

**Verification Method:** Live REST queries against CrossRef API (`https://api.crossref.org/works/<DOI>`) via `scripts/research/verify_references_crossref.py`, cross-checked against `docs/research/literature_review_matrix.csv` and `docs/research/RESEARCH_MANUSCRIPT.md`.
**Machine-Readable Evidence:** `data/research/experiments/reference_verification_crossref.json`

---

## 1. Overall Verification Status: **PASS (19 / 19 Verified via CrossRef)**

| Ref | Verified DOI | First Author (Total Authors) | Year | Verified Journal (Vol:Page / Article) | In Matrix? | In Manuscript? | Status |
|---|---|---|---|---|---|---|---|
| L01 | `10.1016/j.jhydrol.2019.03.073` | Khosravi, Khabat (13) | 2019 | *Journal of Hydrology*, 573:311–323 | Yes | Yes (#8) | **PASS** |
| L02 | `10.1007/s11356-022-23168-5` | Mitra, Rajib (2) | 2022 | *Environmental Science and Pollution Research*, 30(6):16036–16067 | Yes | Yes (#10) | **PASS** |
| L03 | `10.1080/19475705.2022.2112094` | Mitra, Rajib (3) | 2022 | *Geomatics, Natural Hazards and Risk*, 13(1):2183–2226 | Yes | Yes (#11) | **PASS** |
| L04 | `10.1007/s11356-022-22924-x` | Penki, Ramu (3) | 2022 | *Environmental Science and Pollution Research*, 30(44):99062–99075 | Yes | Yes (#15) | **PASS** |
| L05 | `10.1007/s12594-023-2387-9` | Mukherjee, Jayesh (2) | 2023 | *Journal of the Geological Society of India*, 99(6):802–808 | Yes | Yes (#12) | **PASS** |
| L06 | `10.1016/j.jenvman.2022.116813` | Adnan, Mohammed Sarfaraz Gani (8) | 2023 | *Journal of Environmental Management*, 326:116813 | Yes | Yes (#1) | **PASS** |
| L07 | `10.1007/s41748-023-00358-w` | Debnath, Jatan (11) | 2023 | *Earth Systems and Environment*, 7(4):733–760 | Yes | Yes (#4) | **PASS** |
| L08 | `10.1016/j.ssci.2022.105934` | Borowska-Stefańska, Marta (4) | 2023 | *Safety Science*, 157:105934 | Yes | Yes (#3) | **PASS** |
| L09 | `10.1007/s13198-024-02595-2` | Kara, Reshma (2) | 2024 | *Int. J. Syst. Assur. Eng. Manag.* (Advance online pub., no print vol/page in CrossRef) | Yes | Yes (#7) | **PASS** (Advance Pub) |
| L10 | `10.1080/19475705.2024.2311889` | Zhao, Juchao (5) | 2024 | *Geomatics, Natural Hazards and Risk*, 15(1):2311889 | Yes | Yes (#19) | **PASS** |
| L11 | `10.3390/rs16020320` | Ren, Hancheng (7) | 2024 | *Remote Sensing*, 16(2):320 | Yes | Yes (#17) | **PASS** |
| L12 | `10.1016/j.jenvman.2024.121291` | Widya, Liadira Kusuma (6) | 2024 | *Journal of Environmental Management*, 364:121291 | Yes | Yes (#18) | **PASS** |
| L13 | `10.1016/j.jhydrol.2024.130936` | Amiri, Afshin (4) | 2024 | *Journal of Hydrology*, 632:130936 | Yes | Yes (#2) | **PASS** |
| L14 | `10.1007/s40710-024-00683-w` | Efraimidou, Eirini (2) | 2024 | *Environmental Processes*, 11(1):9 | Yes | Yes (#5) | **PASS** |
| L15 | `10.1016/j.ecolind.2023.111417` | Hoang, Duc-Vinh (2) | 2024 | *Ecological Indicators*, 158:111417 | Yes | Yes (#6) | **PASS** |
| L16 | `10.1016/j.scitotenv.2025.180592` | Navarro, Jorge Saavedra (4) | 2025 | *Science of The Total Environment*, 1002:180592 | Yes | Yes (#14) | **PASS** |
| L17 | `10.1016/j.sciaf.2025.e03082` | Mukomberanwa, Nobert Tafadzwa (2) | 2025 | *Scientific African*, 30:e03082 | Yes | Yes (#13) | **PASS** |
| L18 | `10.1038/s41598-026-41014-3` | Rahimi, Mehdi (10) | 2026 | *Scientific Reports*, 16(1):10228 | Yes | Yes (#16) | **PASS** |
| L19 | `10.1016/j.heliyon.2023.e20723` | Leta, Bikila Merga (2) | 2023 | *Heliyon*, 9(10):e20723 | **Fixed (Added)** | Yes (#9) | **PASS** |

---

## 2. Bibliographic Issues Found & Corrected
1. **Matrix–Manuscript Membership Gap (Resolved):** CrossRef audit caught that `Leta & Adugna (2023)` (`10.1016/j.heliyon.2023.e20723`) was cited in `RESEARCH_MANUSCRIPT.md` (#9) while missing from `literature_review_matrix.csv` (18 rows vs. 19 manuscript references). Added as **L19** in `scripts/research/generate_literature_matrix.py`, restoring exact `19/19` alignment across `.csv`, `.md`, and `.xlsx`.
2. **Truncated Author Lists (`et al.`) Replaced:** Replaced abbreviated `et al.` author entries in `RESEARCH_MANUSCRIPT.md` References (`Adnan`, `Debnath`, `Khosravi`, `Rahimi`, `Ren`, `Widya`) with complete CrossRef-verified author rosters, and annotated `Kara & Singh (2024)` explicitly as advance online publication without fabricated print volume/page numbers.
3. **Zero Fabricated/Invalid/Duplicate DOIs:** Every single DOI resolved with `200 OK` against CrossRef with matching publication years, titles, and journals.
