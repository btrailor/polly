# Syntaxis — Spatial Composition review queue

**Pack:** spatial-composition v1.0.0  
**Generated:** 2026-11-03T11:11:54  
**Queue file:** `packs/spatial-composition/review/QUEUE.md`  
**Promotion threshold:** 0.65  

## How to review

1. Render the candidates so you can *see* them:
   ```bash
   node scripts/render-staged-svgs.js
   ```
   then open `packs/spatial-composition/review/renders/index.html`.
2. Judge each candidate **by eye**, not by score. The score measures
   structural quality (balance, variety, stability), not aesthetic merit.
3. Approve by changing `- [ ] approve` to `- [x] approve` below.
4. Promote:
   ```bash
   node scripts/promote-reviewed.js \
        --pack packs/spatial-composition --review packs/spatial-composition/review/QUEUE.md
   ```

Approving here is the ONLY way a candidate enters the live pack.

## Summary

- **Pending review:** 128
- **Already approved** (carried forward, awaiting promotion): 0
- **Already in the live pack:** 12

## Pending review

| # | id | name | score | parents |
|---|----|------|-------|---------|
| 1 | `C-202645094845-001` | Fragmented Dominant | 0.883 | dominant-void + margin-breakout |
| 2 | `C-20261103-001` | Broken Fan | 0.879 | modular-grid + convergent-stream |
| 3 | `C-20261103-022` | Layered Stripes | 0.862 | C-202645-002 + convergent-stream |
| 4 | `C-202644-026` | Voided Expansion | 0.862 | convergent-stream + layered-overlay |
| 5 | `C-202645094845-029` | Diagonal Line | 0.858 | C-202645-008 + dominant-void |
| 6 | `C-20261103-013` | Modular Expansion | 0.854 | modular-grid + radial-expansion |
| 7 | `C-202645-018` | Divergent Line | 0.854 | modular-grid + radial-expansion |
| 8 | `C-202645094845-017` | Asymmetric Modular | 0.854 | modular-grid + radial-expansion |
| 9 | `C-033-018` | Tension Division | 0.845 | layered-overlay + columnar-division |
| 10 | `C-20261103-006` | Woven Grid | 0.844 | C-202645-002 + asymmetric-balance |
| 11 | `C-20261103-023` | Modular Balance | 0.837 | modular-grid + asymmetric-balance |
| 12 | `C-202644-022` | Orbital Inset | 0.828 | convergent-stream + dominant-void |
| 13 | `C-202645094845-027` | Broken Mass | 0.827 | C-202644-021 + dominant-void |
| 14 | `C-202645094845-013` | Convergent Void | 0.826 | dominant-void + layered-overlay |
| 15 | `C-20261103-026` | Convergent Columnar | 0.825 | columnar-division + rhythmic-stripes |
| 16 | `C-202645-001` | Broken Overlay | 0.825 | C-007-003 + dominant-void |
| 17 | `C-20261103-029` | Shifted Expansion | 0.821 | convergent-stream + divergent-fan |
| 18 | `C-202645094845-008` | Voided Divergent | 0.821 | convergent-stream + divergent-fan |
| 19 | `C-033-003` | Modular Sequence | 0.820 | layered-overlay + tension-line |
| 20 | `C-202645094845-014` | Layered Void | 0.820 | layered-overlay + tension-line |
| 21 | `C-202645094845-020` | Orbital Lattice | 0.820 | columnar-division + divergent-fan |
| 22 | `C-033-013` | Woven Composition | 0.820 | tension-line + convergent-stream |
| 23 | `C-202645094845-010` | Convergent Composition | 0.817 | columnar-division + radial-expansion |
| 24 | `C-033-014` | Broken Asymmetry | 0.806 | layered-overlay + divergent-fan |
| 25 | `C-033-020` | Woven Composition | 0.800 | C-007-003 + tension-line |
| 26 | `C-033-030` | Orbital Study | 0.800 | C-007-003 + triangulation |
| 27 | `C-202645-029` | Mirrored Division | 0.800 | C-007-003 + asymmetric-balance |
| 28 | `C-202644-012` | Modular Grid | 0.797 | C-007-003 + nested-inset |
| 29 | `C-202644-025` | Stacked Overlay | 0.797 | triangulation + divergent-fan |
| 30 | `C-202645-027` | Shifted Asymmetry | 0.796 | triangulation + nested-inset |
| 31 | `C-202645094845-003` | Shifted Mass | 0.796 | triangulation + nested-inset |
| 32 | `C-033-005` | Marginal Composition | 0.796 | rhythmic-stripes + C-007-002 |
| 33 | `C-202645-010` | Mirrored Rhythmic | 0.796 | rhythmic-stripes + C-007-002 |
| 34 | `C-20261103-027` | Voided Stripes | 0.795 | modular-grid + C-202645-002 |
| 35 | `C-202644-009` | Woven Stripes | 0.792 | asymmetric-balance + modular-grid |
| 36 | `C-202645094845-011` | Marginal Asymmetric | 0.792 | asymmetric-balance + modular-grid |
| 37 | `C-202645094845-021` | Cellular Drift | 0.790 | convergent-stream + rhythmic-stripes |
| 38 | `C-202644-019` | Mirrored Grid | 0.789 | modular-grid + divergent-fan |
| 39 | `C-202645094845-007` | Radial Composition | 0.789 | rhythmic-stripes + dominant-void |
| 40 | `C-202645-020` | Mirrored Convergent | 0.787 | rhythmic-stripes + convergent-stream |
| 41 | `C-033-028` | Fragmented Mass | 0.787 | asymmetric-balance + margin-breakout |
| 42 | `C-202644-024` | Voided Margin | 0.787 | asymmetric-balance + margin-breakout |
| 43 | `C-20261103-008` | Asymmetric Stripes | 0.785 | columnar-division + C-033-002 |
| 44 | `C-20261103-002` | Shifted Stream | 0.784 | C-033-002 + nested-inset |
| 45 | `C-033-024` | Nested Inset | 0.783 | nested-inset + columnar-division |
| 46 | `C-20261103-011` | Asymmetric Mass | 0.783 | nested-inset + dominant-void |
| 47 | `C-202644-001` | Layered Study | 0.783 | nested-inset + dominant-void |
| 48 | `C-202645094845-002` | Fragmented Asymmetry | 0.781 | convergent-stream + margin-breakout |
| 49 | `C-033-017` | Divergent Sequence | 0.777 | tension-line + nested-inset |
| 50 | `C-202645-026` | Line Expansion | 0.777 | tension-line + nested-inset |
| 51 | `C-033-004` | Fragmented Expansion | 0.773 | columnar-division + convergent-stream |
| 52 | `C-033-012` | Marginal Line | 0.772 | margin-breakout + convergent-stream |
| 53 | `C-20261103-021` | Orbital Triangulation | 0.771 | asymmetric-balance + tension-line |
| 54 | `C-202644-030` | Asymmetric Field | 0.770 | C-007-003 + rhythmic-stripes |
| 55 | `C-202645094845-026` | Layered Study | 0.767 | rhythmic-stripes + C-033-002 |
| 56 | `C-202644-017` | Divergent Balance | 0.767 | asymmetric-balance + nested-inset |
| 57 | `C-20261103-030` | Cellular Composition | 0.767 | layered-overlay + triangulation |
| 58 | `C-033-021` | Nested Void | 0.766 | dominant-void + columnar-division |
| 59 | `C-033-006` | Woven Triangulation | 0.765 | modular-grid + tension-line |
| 60 | `C-202644-002` | Rhythmic Triangulation | 0.765 | modular-grid + tension-line |
| 61 | `C-202645-013` | Convergent Void | 0.764 | C-007-003 + radial-expansion |
| 62 | `C-20261103-014` | Convergent Inset | 0.764 | layered-overlay + nested-inset |
| 63 | `C-202645-021` | Layered Overlay | 0.764 | layered-overlay + nested-inset |
| 64 | `C-202645094845-022` | Nested Inset | 0.764 | layered-overlay + nested-inset |
| 65 | `C-20261103-007` | Nested Breakout | 0.763 | nested-inset + C-202644-021 |
| 66 | `C-20261103-019` | Rhythmic Expansion | 0.763 | columnar-division + margin-breakout |
| 67 | `C-202645094845-009` | Diagonal Fan | 0.763 | columnar-division + modular-grid |
| 68 | `C-202645094845-028` | Asymmetric Margin | 0.763 | columnar-division + margin-breakout |
| 69 | `C-202644-020` | Convergent Stripes | 0.762 | C-007-003 + C-007-002 |
| 70 | `C-202645094845-030` | Stripes Overlay | 0.762 | C-033-002 + tension-line |
| 71 | `C-202645-015` | Radial Overlay | 0.758 | C-007-003 + divergent-fan |
| 72 | `C-033-025` | Woven Inset | 0.755 | rhythmic-stripes + C-007-003 |
| 73 | `C-202645-011` | Asymmetric Drift | 0.755 | layered-overlay + C-007-003 |
| 74 | `C-202645-014` | Stacked Inset | 0.755 | margin-breakout + columnar-division |
| 75 | `C-202644-008` | Stacked Drift | 0.754 | nested-inset + C-007-002 |
| 76 | `C-033-016` | Broken Study | 0.751 | dominant-void + C-007-003 |
| 77 | `C-033-027` | Cellular Lattice | 0.744 | tension-line + C-007-002 |
| 78 | `C-202644-015` | Broken Grid | 0.744 | C-007-002 + tension-line |
| 79 | `C-202645094845-019` | Woven Line | 0.742 | C-033-002 + modular-grid |
| 80 | `C-20261103-003` | Voided Margin | 0.740 | margin-breakout + C-202644-021 |
| 81 | `C-202644-027` | Fragmented Convergent | 0.740 | convergent-stream + C-007-003 |
| 82 | `C-202645094845-024` | Convergent Mass | 0.737 | dominant-void + triangulation |
| 83 | `C-202644-018` | Stacked Sequence | 0.736 | tension-line + asymmetric-balance |
| 84 | `C-033-007` | Diagonal Division | 0.734 | columnar-division + tension-line |
| 85 | `C-202644-010` | Marginal Tension | 0.734 | columnar-division + tension-line |
| 86 | `C-20261103-018` | Diagonal Triangulation | 0.734 | C-202645-002 + tension-line |
| 87 | `C-202645094845-005` | Modular Void | 0.734 | C-202645-002 + tension-line |
| 88 | `C-20261103-012` | Asymmetric Stream | 0.733 | rhythmic-stripes + asymmetric-balance |
| 89 | `C-033-015` | Mirrored Fan | 0.731 | C-007-003 + convergent-stream |
| 90 | `C-202645-003` | Rhythmic Convergent | 0.731 | C-007-003 + convergent-stream |
| 91 | `C-202644-014` | Divergent Breakout | 0.722 | C-007-002 + dominant-void |
| 92 | `C-20261103-005` | Margin Composition | 0.718 | nested-inset + margin-breakout |
| 93 | `C-033-022` | Tension Stripes | 0.718 | triangulation + layered-overlay |
| 94 | `C-033-029` | Asymmetric Inset | 0.713 | divergent-fan + C-007-002 |
| 95 | `C-202644-029` | Tension Fan | 0.713 | C-007-002 + divergent-fan |
| 96 | `C-202645-024` | Stacked Inset | 0.713 | divergent-fan + C-007-002 |
| 97 | `C-202645094845-015` | Woven Overlay | 0.713 | margin-breakout + C-202645-008 |
| 98 | `C-202644-023` | Division Stripes | 0.711 | C-007-002 + radial-expansion |
| 99 | `C-202645-023` | Rhythmic Mass | 0.711 | modular-grid + rhythmic-stripes |
| 100 | `C-202645-025` | Stacked Drift | 0.710 | C-007-002 + C-007-003 |
| 101 | `C-202645-005` | Modular Asymmetry | 0.710 | divergent-fan + columnar-division |
| 102 | `C-033-001` | Fragmented Mass | 0.709 | margin-breakout + rhythmic-stripes |
| 103 | `C-033-008` | Stacked Stripes | 0.708 | tension-line + margin-breakout |
| 104 | `C-202644-004` | Convergent Mass | 0.708 | margin-breakout + tension-line |
| 105 | `C-202645-016` | Layered Margin | 0.708 | tension-line + margin-breakout |
| 106 | `C-202645-012` | Layered Inset | 0.702 | radial-expansion + asymmetric-balance |
| 107 | `C-202645-028` | Convergent Drift | 0.694 | C-007-002 + convergent-stream |
| 108 | `C-20261103-015` | Mirrored Rhythmic | 0.691 | rhythmic-stripes + tension-line |
| 109 | `C-202645094845-016` | Woven Inset | 0.691 | rhythmic-stripes + tension-line |
| 110 | `C-202645094845-006` | Layered Asymmetry | 0.691 | asymmetric-balance + radial-expansion |
| 111 | `C-20261103-028` | Orbital Expansion | 0.690 | columnar-division + triangulation |
| 112 | `C-202645094845-004` | Layered Fan | 0.688 | divergent-fan + C-202645-002 |
| 113 | `C-202644-006` | Convergent Mass | 0.685 | rhythmic-stripes + radial-expansion |
| 114 | `C-202645-006` | Convergent Asymmetry | 0.685 | rhythmic-stripes + radial-expansion |
| 115 | `C-20261103-004` | Convergent Sequence | 0.683 | triangulation + tension-line |
| 116 | `C-033-010` | Tension Mass | 0.680 | triangulation + modular-grid |
| 117 | `C-202645094845-012` | Nested Stripes | 0.680 | triangulation + modular-grid |
| 118 | `C-202645-004` | Tension Lattice | 0.673 | C-007-003 + modular-grid |
| 119 | `C-20261103-024` | Fragmented Drift | 0.672 | C-202645-008 + modular-grid |
| 120 | `C-20261103-009` | Fragmented Line | 0.670 | triangulation + C-202645-008 |
| 121 | `C-033-026` | Layered Fan | 0.670 | rhythmic-stripes + divergent-fan |
| 122 | `C-202644-016` | Radial Fan | 0.670 | rhythmic-stripes + divergent-fan |
| 123 | `C-20261103-025` | Woven Fan | 0.664 | C-033-002 + convergent-stream |
| 124 | `C-033-009` | Stacked Asymmetry | 0.663 | margin-breakout + triangulation |
| 125 | `C-007-001` | Woven Mass | 0.662 | asymmetric-balance + triangulation |
| 126 | `C-20261103-016` | Rhythmic Balance | 0.662 | asymmetric-balance + triangulation |
| 127 | `C-20261103-017` | Voided Composition | 0.651 | divergent-fan + asymmetric-balance |
| 128 | `C-202645094845-025` | Convergent Stream | 0.651 | convergent-stream + triangulation |

---

## Candidates in detail

### Fragmented Dominant (`C-202645094845-001`)

- [ ] approve
- **Score:** 0.883
- **Parents:** dominant-void + margin-breakout
- **Staged:** 2026-11-03T14:48:45.905Z

### Broken Fan (`C-20261103-001`)

- [ ] approve
- **Score:** 0.879
- **Parents:** modular-grid + convergent-stream
- **Staged:** 2026-11-03T16:10:43.473Z

### Layered Stripes (`C-20261103-022`)

- [ ] approve
- **Score:** 0.862
- **Parents:** C-202645-002 + convergent-stream
- **Staged:** 2026-11-03T16:10:43.475Z

### Voided Expansion (`C-202644-026`)

- [ ] approve
- **Score:** 0.862
- **Parents:** convergent-stream + layered-overlay
- **Staged:** 2026-10-29T15:41:58.035Z

### Diagonal Line (`C-202645094845-029`)

- [ ] approve
- **Score:** 0.858
- **Parents:** C-202645-008 + dominant-void
- **Staged:** 2026-11-03T14:48:45.907Z

### Modular Expansion (`C-20261103-013`)

- [ ] approve
- **Score:** 0.854
- **Parents:** modular-grid + radial-expansion
- **Staged:** 2026-11-03T16:10:43.474Z

### Divergent Line (`C-202645-018`)

- [ ] approve
- **Score:** 0.854
- **Parents:** modular-grid + radial-expansion
- **Staged:** 2026-11-02T14:00:00.234Z

### Asymmetric Modular (`C-202645094845-017`)

- [ ] approve
- **Score:** 0.854
- **Parents:** modular-grid + radial-expansion
- **Staged:** 2026-11-03T14:48:45.907Z

### Tension Division (`C-033-018`)

- [ ] approve
- **Score:** 0.845
- **Parents:** layered-overlay + columnar-division
- **Staged:** 2026-08-10T13:00:00.259Z

### Woven Grid (`C-20261103-006`)

- [ ] approve
- **Score:** 0.844
- **Parents:** C-202645-002 + asymmetric-balance
- **Staged:** 2026-11-03T16:10:43.474Z

### Modular Balance (`C-20261103-023`)

- [ ] approve
- **Score:** 0.837
- **Parents:** modular-grid + asymmetric-balance
- **Staged:** 2026-11-03T16:10:43.475Z

### Orbital Inset (`C-202644-022`)

- [ ] approve
- **Score:** 0.828
- **Parents:** convergent-stream + dominant-void
- **Staged:** 2026-10-29T15:41:58.034Z

### Broken Mass (`C-202645094845-027`)

- [ ] approve
- **Score:** 0.827
- **Parents:** C-202644-021 + dominant-void
- **Staged:** 2026-11-03T14:48:45.907Z

### Convergent Void (`C-202645094845-013`)

- [ ] approve
- **Score:** 0.826
- **Parents:** dominant-void + layered-overlay
- **Staged:** 2026-11-03T14:48:45.906Z

### Convergent Columnar (`C-20261103-026`)

- [ ] approve
- **Score:** 0.825
- **Parents:** columnar-division + rhythmic-stripes
- **Staged:** 2026-11-03T16:10:43.475Z

### Broken Overlay (`C-202645-001`)

- [ ] approve
- **Score:** 0.825
- **Parents:** C-007-003 + dominant-void
- **Staged:** 2026-11-02T14:00:00.233Z

### Shifted Expansion (`C-20261103-029`)

- [ ] approve
- **Score:** 0.821
- **Parents:** convergent-stream + divergent-fan
- **Staged:** 2026-11-03T16:10:43.475Z

### Voided Divergent (`C-202645094845-008`)

- [ ] approve
- **Score:** 0.821
- **Parents:** convergent-stream + divergent-fan
- **Staged:** 2026-11-03T14:48:45.906Z

### Modular Sequence (`C-033-003`)

- [ ] approve
- **Score:** 0.820
- **Parents:** layered-overlay + tension-line
- **Staged:** 2026-08-10T13:00:00.254Z

### Layered Void (`C-202645094845-014`)

- [ ] approve
- **Score:** 0.820
- **Parents:** layered-overlay + tension-line
- **Staged:** 2026-11-03T14:48:45.906Z

### Orbital Lattice (`C-202645094845-020`)

- [ ] approve
- **Score:** 0.820
- **Parents:** columnar-division + divergent-fan
- **Staged:** 2026-11-03T14:48:45.907Z

### Woven Composition (`C-033-013`)

- [ ] approve
- **Score:** 0.820
- **Parents:** tension-line + convergent-stream
- **Staged:** 2026-08-10T13:00:00.259Z

### Convergent Composition (`C-202645094845-010`)

- [ ] approve
- **Score:** 0.817
- **Parents:** columnar-division + radial-expansion
- **Staged:** 2026-11-03T14:48:45.906Z

### Broken Asymmetry (`C-033-014`)

- [ ] approve
- **Score:** 0.806
- **Parents:** layered-overlay + divergent-fan
- **Staged:** 2026-08-10T13:00:00.259Z

### Woven Composition (`C-033-020`)

- [ ] approve
- **Score:** 0.800
- **Parents:** C-007-003 + tension-line
- **Staged:** 2026-08-10T13:00:00.259Z

### Orbital Study (`C-033-030`)

- [ ] approve
- **Score:** 0.800
- **Parents:** C-007-003 + triangulation
- **Staged:** 2026-08-10T13:00:00.260Z

### Mirrored Division (`C-202645-029`)

- [ ] approve
- **Score:** 0.800
- **Parents:** C-007-003 + asymmetric-balance
- **Staged:** 2026-11-02T14:00:00.235Z

### Modular Grid (`C-202644-012`)

- [ ] approve
- **Score:** 0.797
- **Parents:** C-007-003 + nested-inset
- **Staged:** 2026-10-29T15:41:58.034Z

### Stacked Overlay (`C-202644-025`)

- [ ] approve
- **Score:** 0.797
- **Parents:** triangulation + divergent-fan
- **Staged:** 2026-10-29T15:41:58.035Z

### Shifted Asymmetry (`C-202645-027`)

- [ ] approve
- **Score:** 0.796
- **Parents:** triangulation + nested-inset
- **Staged:** 2026-11-02T14:00:00.235Z

### Shifted Mass (`C-202645094845-003`)

- [ ] approve
- **Score:** 0.796
- **Parents:** triangulation + nested-inset
- **Staged:** 2026-11-03T14:48:45.906Z

### Marginal Composition (`C-033-005`)

- [ ] approve
- **Score:** 0.796
- **Parents:** rhythmic-stripes + C-007-002
- **Staged:** 2026-08-10T13:00:00.258Z

### Mirrored Rhythmic (`C-202645-010`)

- [ ] approve
- **Score:** 0.796
- **Parents:** rhythmic-stripes + C-007-002
- **Staged:** 2026-11-02T14:00:00.234Z

### Voided Stripes (`C-20261103-027`)

- [ ] approve
- **Score:** 0.795
- **Parents:** modular-grid + C-202645-002
- **Staged:** 2026-11-03T16:10:43.475Z

### Woven Stripes (`C-202644-009`)

- [ ] approve
- **Score:** 0.792
- **Parents:** asymmetric-balance + modular-grid
- **Staged:** 2026-10-29T15:41:58.034Z

### Marginal Asymmetric (`C-202645094845-011`)

- [ ] approve
- **Score:** 0.792
- **Parents:** asymmetric-balance + modular-grid
- **Staged:** 2026-11-03T14:48:45.906Z

### Cellular Drift (`C-202645094845-021`)

- [ ] approve
- **Score:** 0.790
- **Parents:** convergent-stream + rhythmic-stripes
- **Staged:** 2026-11-03T14:48:45.907Z

### Mirrored Grid (`C-202644-019`)

- [ ] approve
- **Score:** 0.789
- **Parents:** modular-grid + divergent-fan
- **Staged:** 2026-10-29T15:41:58.034Z

### Radial Composition (`C-202645094845-007`)

- [ ] approve
- **Score:** 0.789
- **Parents:** rhythmic-stripes + dominant-void
- **Staged:** 2026-11-03T14:48:45.906Z

### Mirrored Convergent (`C-202645-020`)

- [ ] approve
- **Score:** 0.787
- **Parents:** rhythmic-stripes + convergent-stream
- **Staged:** 2026-11-02T14:00:00.234Z

### Fragmented Mass (`C-033-028`)

- [ ] approve
- **Score:** 0.787
- **Parents:** asymmetric-balance + margin-breakout
- **Staged:** 2026-08-10T13:00:00.260Z

### Voided Margin (`C-202644-024`)

- [ ] approve
- **Score:** 0.787
- **Parents:** asymmetric-balance + margin-breakout
- **Staged:** 2026-10-29T15:41:58.035Z

### Asymmetric Stripes (`C-20261103-008`)

- [ ] approve
- **Score:** 0.785
- **Parents:** columnar-division + C-033-002
- **Staged:** 2026-11-03T16:10:43.474Z

### Shifted Stream (`C-20261103-002`)

- [ ] approve
- **Score:** 0.784
- **Parents:** C-033-002 + nested-inset
- **Staged:** 2026-11-03T16:10:43.474Z

### Nested Inset (`C-033-024`)

- [ ] approve
- **Score:** 0.783
- **Parents:** nested-inset + columnar-division
- **Staged:** 2026-08-10T13:00:00.260Z

### Asymmetric Mass (`C-20261103-011`)

- [ ] approve
- **Score:** 0.783
- **Parents:** nested-inset + dominant-void
- **Staged:** 2026-11-03T16:10:43.474Z

### Layered Study (`C-202644-001`)

- [ ] approve
- **Score:** 0.783
- **Parents:** nested-inset + dominant-void
- **Staged:** 2026-10-29T15:41:58.033Z

### Fragmented Asymmetry (`C-202645094845-002`)

- [ ] approve
- **Score:** 0.781
- **Parents:** convergent-stream + margin-breakout
- **Staged:** 2026-11-03T14:48:45.906Z

### Divergent Sequence (`C-033-017`)

- [ ] approve
- **Score:** 0.777
- **Parents:** tension-line + nested-inset
- **Staged:** 2026-08-10T13:00:00.259Z

### Line Expansion (`C-202645-026`)

- [ ] approve
- **Score:** 0.777
- **Parents:** tension-line + nested-inset
- **Staged:** 2026-11-02T14:00:00.234Z

### Fragmented Expansion (`C-033-004`)

- [ ] approve
- **Score:** 0.773
- **Parents:** columnar-division + convergent-stream
- **Staged:** 2026-08-10T13:00:00.258Z

### Marginal Line (`C-033-012`)

- [ ] approve
- **Score:** 0.772
- **Parents:** margin-breakout + convergent-stream
- **Staged:** 2026-08-10T13:00:00.259Z

### Orbital Triangulation (`C-20261103-021`)

- [ ] approve
- **Score:** 0.771
- **Parents:** asymmetric-balance + tension-line
- **Staged:** 2026-11-03T16:10:43.475Z

### Asymmetric Field (`C-202644-030`)

- [ ] approve
- **Score:** 0.770
- **Parents:** C-007-003 + rhythmic-stripes
- **Staged:** 2026-10-29T15:41:58.035Z

### Layered Study (`C-202645094845-026`)

- [ ] approve
- **Score:** 0.767
- **Parents:** rhythmic-stripes + C-033-002
- **Staged:** 2026-11-03T14:48:45.907Z

### Divergent Balance (`C-202644-017`)

- [ ] approve
- **Score:** 0.767
- **Parents:** asymmetric-balance + nested-inset
- **Staged:** 2026-10-29T15:41:58.034Z

### Cellular Composition (`C-20261103-030`)

- [ ] approve
- **Score:** 0.767
- **Parents:** layered-overlay + triangulation
- **Staged:** 2026-11-03T16:10:43.476Z

### Nested Void (`C-033-021`)

- [ ] approve
- **Score:** 0.766
- **Parents:** dominant-void + columnar-division
- **Staged:** 2026-08-10T13:00:00.259Z

### Woven Triangulation (`C-033-006`)

- [ ] approve
- **Score:** 0.765
- **Parents:** modular-grid + tension-line
- **Staged:** 2026-08-10T13:00:00.258Z

### Rhythmic Triangulation (`C-202644-002`)

- [ ] approve
- **Score:** 0.765
- **Parents:** modular-grid + tension-line
- **Staged:** 2026-10-29T15:41:58.033Z

### Convergent Void (`C-202645-013`)

- [ ] approve
- **Score:** 0.764
- **Parents:** C-007-003 + radial-expansion
- **Staged:** 2026-11-02T14:00:00.234Z

### Convergent Inset (`C-20261103-014`)

- [ ] approve
- **Score:** 0.764
- **Parents:** layered-overlay + nested-inset
- **Staged:** 2026-11-03T16:10:43.475Z

### Layered Overlay (`C-202645-021`)

- [ ] approve
- **Score:** 0.764
- **Parents:** layered-overlay + nested-inset
- **Staged:** 2026-11-02T14:00:00.234Z

### Nested Inset (`C-202645094845-022`)

- [ ] approve
- **Score:** 0.764
- **Parents:** layered-overlay + nested-inset
- **Staged:** 2026-11-03T14:48:45.907Z

### Nested Breakout (`C-20261103-007`)

- [ ] approve
- **Score:** 0.763
- **Parents:** nested-inset + C-202644-021
- **Staged:** 2026-11-03T16:10:43.474Z

### Rhythmic Expansion (`C-20261103-019`)

- [ ] approve
- **Score:** 0.763
- **Parents:** columnar-division + margin-breakout
- **Staged:** 2026-11-03T16:10:43.475Z

### Diagonal Fan (`C-202645094845-009`)

- [ ] approve
- **Score:** 0.763
- **Parents:** columnar-division + modular-grid
- **Staged:** 2026-11-03T14:48:45.906Z

### Asymmetric Margin (`C-202645094845-028`)

- [ ] approve
- **Score:** 0.763
- **Parents:** columnar-division + margin-breakout
- **Staged:** 2026-11-03T14:48:45.907Z

### Convergent Stripes (`C-202644-020`)

- [ ] approve
- **Score:** 0.762
- **Parents:** C-007-003 + C-007-002
- **Staged:** 2026-10-29T15:41:58.034Z

### Stripes Overlay (`C-202645094845-030`)

- [ ] approve
- **Score:** 0.762
- **Parents:** C-033-002 + tension-line
- **Staged:** 2026-11-03T14:48:45.907Z

### Radial Overlay (`C-202645-015`)

- [ ] approve
- **Score:** 0.758
- **Parents:** C-007-003 + divergent-fan
- **Staged:** 2026-11-02T14:00:00.234Z

### Woven Inset (`C-033-025`)

- [ ] approve
- **Score:** 0.755
- **Parents:** rhythmic-stripes + C-007-003
- **Staged:** 2026-08-10T13:00:00.260Z

### Asymmetric Drift (`C-202645-011`)

- [ ] approve
- **Score:** 0.755
- **Parents:** layered-overlay + C-007-003
- **Staged:** 2026-11-02T14:00:00.234Z

### Stacked Inset (`C-202645-014`)

- [ ] approve
- **Score:** 0.755
- **Parents:** margin-breakout + columnar-division
- **Staged:** 2026-11-02T14:00:00.234Z

### Stacked Drift (`C-202644-008`)

- [ ] approve
- **Score:** 0.754
- **Parents:** nested-inset + C-007-002
- **Staged:** 2026-10-29T15:41:58.034Z

### Broken Study (`C-033-016`)

- [ ] approve
- **Score:** 0.751
- **Parents:** dominant-void + C-007-003
- **Staged:** 2026-08-10T13:00:00.259Z

### Cellular Lattice (`C-033-027`)

- [ ] approve
- **Score:** 0.744
- **Parents:** tension-line + C-007-002
- **Staged:** 2026-08-10T13:00:00.260Z

### Broken Grid (`C-202644-015`)

- [ ] approve
- **Score:** 0.744
- **Parents:** C-007-002 + tension-line
- **Staged:** 2026-10-29T15:41:58.034Z

### Woven Line (`C-202645094845-019`)

- [ ] approve
- **Score:** 0.742
- **Parents:** C-033-002 + modular-grid
- **Staged:** 2026-11-03T14:48:45.907Z

### Voided Margin (`C-20261103-003`)

- [ ] approve
- **Score:** 0.740
- **Parents:** margin-breakout + C-202644-021
- **Staged:** 2026-11-03T16:10:43.474Z

### Fragmented Convergent (`C-202644-027`)

- [ ] approve
- **Score:** 0.740
- **Parents:** convergent-stream + C-007-003
- **Staged:** 2026-10-29T15:41:58.035Z

### Convergent Mass (`C-202645094845-024`)

- [ ] approve
- **Score:** 0.737
- **Parents:** dominant-void + triangulation
- **Staged:** 2026-11-03T14:48:45.907Z

### Stacked Sequence (`C-202644-018`)

- [ ] approve
- **Score:** 0.736
- **Parents:** tension-line + asymmetric-balance
- **Staged:** 2026-10-29T15:41:58.034Z

### Diagonal Division (`C-033-007`)

- [ ] approve
- **Score:** 0.734
- **Parents:** columnar-division + tension-line
- **Staged:** 2026-08-10T13:00:00.258Z

### Marginal Tension (`C-202644-010`)

- [ ] approve
- **Score:** 0.734
- **Parents:** columnar-division + tension-line
- **Staged:** 2026-10-29T15:41:58.034Z

### Diagonal Triangulation (`C-20261103-018`)

- [ ] approve
- **Score:** 0.734
- **Parents:** C-202645-002 + tension-line
- **Staged:** 2026-11-03T16:10:43.475Z

### Modular Void (`C-202645094845-005`)

- [ ] approve
- **Score:** 0.734
- **Parents:** C-202645-002 + tension-line
- **Staged:** 2026-11-03T14:48:45.906Z

### Asymmetric Stream (`C-20261103-012`)

- [ ] approve
- **Score:** 0.733
- **Parents:** rhythmic-stripes + asymmetric-balance
- **Staged:** 2026-11-03T16:10:43.474Z

### Mirrored Fan (`C-033-015`)

- [ ] approve
- **Score:** 0.731
- **Parents:** C-007-003 + convergent-stream
- **Staged:** 2026-08-10T13:00:00.259Z

### Rhythmic Convergent (`C-202645-003`)

- [ ] approve
- **Score:** 0.731
- **Parents:** C-007-003 + convergent-stream
- **Staged:** 2026-11-02T14:00:00.233Z

### Divergent Breakout (`C-202644-014`)

- [ ] approve
- **Score:** 0.722
- **Parents:** C-007-002 + dominant-void
- **Staged:** 2026-10-29T15:41:58.034Z

### Margin Composition (`C-20261103-005`)

- [ ] approve
- **Score:** 0.718
- **Parents:** nested-inset + margin-breakout
- **Staged:** 2026-11-03T16:10:43.474Z

### Tension Stripes (`C-033-022`)

- [ ] approve
- **Score:** 0.718
- **Parents:** triangulation + layered-overlay
- **Staged:** 2026-08-10T13:00:00.259Z

### Asymmetric Inset (`C-033-029`)

- [ ] approve
- **Score:** 0.713
- **Parents:** divergent-fan + C-007-002
- **Staged:** 2026-08-10T13:00:00.260Z

### Tension Fan (`C-202644-029`)

- [ ] approve
- **Score:** 0.713
- **Parents:** C-007-002 + divergent-fan
- **Staged:** 2026-10-29T15:41:58.035Z

### Stacked Inset (`C-202645-024`)

- [ ] approve
- **Score:** 0.713
- **Parents:** divergent-fan + C-007-002
- **Staged:** 2026-11-02T14:00:00.234Z

### Woven Overlay (`C-202645094845-015`)

- [ ] approve
- **Score:** 0.713
- **Parents:** margin-breakout + C-202645-008
- **Staged:** 2026-11-03T14:48:45.907Z

### Division Stripes (`C-202644-023`)

- [ ] approve
- **Score:** 0.711
- **Parents:** C-007-002 + radial-expansion
- **Staged:** 2026-10-29T15:41:58.034Z

### Rhythmic Mass (`C-202645-023`)

- [ ] approve
- **Score:** 0.711
- **Parents:** modular-grid + rhythmic-stripes
- **Staged:** 2026-11-02T14:00:00.234Z

### Stacked Drift (`C-202645-025`)

- [ ] approve
- **Score:** 0.710
- **Parents:** C-007-002 + C-007-003
- **Staged:** 2026-11-02T14:00:00.234Z

### Modular Asymmetry (`C-202645-005`)

- [ ] approve
- **Score:** 0.710
- **Parents:** divergent-fan + columnar-division
- **Staged:** 2026-11-02T14:00:00.233Z

### Fragmented Mass (`C-033-001`)

- [ ] approve
- **Score:** 0.709
- **Parents:** margin-breakout + rhythmic-stripes
- **Staged:** 2026-08-10T13:00:00.252Z

### Stacked Stripes (`C-033-008`)

- [ ] approve
- **Score:** 0.708
- **Parents:** tension-line + margin-breakout
- **Staged:** 2026-08-10T13:00:00.258Z

### Convergent Mass (`C-202644-004`)

- [ ] approve
- **Score:** 0.708
- **Parents:** margin-breakout + tension-line
- **Staged:** 2026-10-29T15:41:58.034Z

### Layered Margin (`C-202645-016`)

- [ ] approve
- **Score:** 0.708
- **Parents:** tension-line + margin-breakout
- **Staged:** 2026-11-02T14:00:00.234Z

### Layered Inset (`C-202645-012`)

- [ ] approve
- **Score:** 0.702
- **Parents:** radial-expansion + asymmetric-balance
- **Staged:** 2026-11-02T14:00:00.234Z

### Convergent Drift (`C-202645-028`)

- [ ] approve
- **Score:** 0.694
- **Parents:** C-007-002 + convergent-stream
- **Staged:** 2026-11-02T14:00:00.235Z

### Mirrored Rhythmic (`C-20261103-015`)

- [ ] approve
- **Score:** 0.691
- **Parents:** rhythmic-stripes + tension-line
- **Staged:** 2026-11-03T16:10:43.475Z

### Woven Inset (`C-202645094845-016`)

- [ ] approve
- **Score:** 0.691
- **Parents:** rhythmic-stripes + tension-line
- **Staged:** 2026-11-03T14:48:45.907Z

### Layered Asymmetry (`C-202645094845-006`)

- [ ] approve
- **Score:** 0.691
- **Parents:** asymmetric-balance + radial-expansion
- **Staged:** 2026-11-03T14:48:45.906Z

### Orbital Expansion (`C-20261103-028`)

- [ ] approve
- **Score:** 0.690
- **Parents:** columnar-division + triangulation
- **Staged:** 2026-11-03T16:10:43.475Z

### Layered Fan (`C-202645094845-004`)

- [ ] approve
- **Score:** 0.688
- **Parents:** divergent-fan + C-202645-002
- **Staged:** 2026-11-03T14:48:45.906Z

### Convergent Mass (`C-202644-006`)

- [ ] approve
- **Score:** 0.685
- **Parents:** rhythmic-stripes + radial-expansion
- **Staged:** 2026-10-29T15:41:58.034Z

### Convergent Asymmetry (`C-202645-006`)

- [ ] approve
- **Score:** 0.685
- **Parents:** rhythmic-stripes + radial-expansion
- **Staged:** 2026-11-02T14:00:00.233Z

### Convergent Sequence (`C-20261103-004`)

- [ ] approve
- **Score:** 0.683
- **Parents:** triangulation + tension-line
- **Staged:** 2026-11-03T16:10:43.474Z

### Tension Mass (`C-033-010`)

- [ ] approve
- **Score:** 0.680
- **Parents:** triangulation + modular-grid
- **Staged:** 2026-08-10T13:00:00.258Z

### Nested Stripes (`C-202645094845-012`)

- [ ] approve
- **Score:** 0.680
- **Parents:** triangulation + modular-grid
- **Staged:** 2026-11-03T14:48:45.906Z

### Tension Lattice (`C-202645-004`)

- [ ] approve
- **Score:** 0.673
- **Parents:** C-007-003 + modular-grid
- **Staged:** 2026-11-02T14:00:00.233Z

### Fragmented Drift (`C-20261103-024`)

- [ ] approve
- **Score:** 0.672
- **Parents:** C-202645-008 + modular-grid
- **Staged:** 2026-11-03T16:10:43.475Z

### Fragmented Line (`C-20261103-009`)

- [ ] approve
- **Score:** 0.670
- **Parents:** triangulation + C-202645-008
- **Staged:** 2026-11-03T16:10:43.474Z

### Layered Fan (`C-033-026`)

- [ ] approve
- **Score:** 0.670
- **Parents:** rhythmic-stripes + divergent-fan
- **Staged:** 2026-08-10T13:00:00.260Z

### Radial Fan (`C-202644-016`)

- [ ] approve
- **Score:** 0.670
- **Parents:** rhythmic-stripes + divergent-fan
- **Staged:** 2026-10-29T15:41:58.034Z

### Woven Fan (`C-20261103-025`)

- [ ] approve
- **Score:** 0.664
- **Parents:** C-033-002 + convergent-stream
- **Staged:** 2026-11-03T16:10:43.475Z

### Stacked Asymmetry (`C-033-009`)

- [ ] approve
- **Score:** 0.663
- **Parents:** margin-breakout + triangulation
- **Staged:** 2026-08-10T13:00:00.258Z

### Woven Mass (`C-007-001`)

- [ ] approve
- **Score:** 0.662
- **Parents:** asymmetric-balance + triangulation
- **Staged:** 2026-07-28T23:46:49.976Z

### Rhythmic Balance (`C-20261103-016`)

- [ ] approve
- **Score:** 0.662
- **Parents:** asymmetric-balance + triangulation
- **Staged:** 2026-11-03T16:10:43.475Z

### Voided Composition (`C-20261103-017`)

- [ ] approve
- **Score:** 0.651
- **Parents:** divergent-fan + asymmetric-balance
- **Staged:** 2026-11-03T16:10:43.475Z

### Convergent Stream (`C-202645094845-025`)

- [ ] approve
- **Score:** 0.651
- **Parents:** convergent-stream + triangulation
- **Staged:** 2026-11-03T14:48:45.907Z

---

## Already in the live pack

- `C-202645-002` Fragmented Void (score 0.898) — promoted
- `C-202644-003` Diagonal Stripes (score 0.897) — promoted
- `C-202644-028` Layered Lattice (score 0.883) — promoted
- `C-202644-013` Layered Study (score 0.851) — promoted
- `C-033-002` Asymmetric Stripes (score 0.845) — promoted
- `C-007-003` Convergent Composition (score 0.843) — promoted
- `C-202645-008` Diagonal Composition (score 0.841) — promoted
- `C-202644-021` Asymmetric Study (score 0.825) — promoted
- `C-202645-030` Asymmetric Lattice (score 0.820) — promoted
- `C-202645-017` Woven Grid (score 0.817) — promoted
- `C-202644-011` Stacked Composition (score 0.803) — promoted
- `C-007-002` Rhythmic Division (score 0.708) — promoted
