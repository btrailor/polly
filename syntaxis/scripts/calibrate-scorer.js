#!/opt/homebrew/bin/node
/**
 * Structural Scorer Calibration
 *
 * Runs every live Lexicon move against multiple canvas dimensions and seeds,
 * records structural scores and sub-metrics, and establishes baselines.
 *
 * Output: calibration-baseline.json + calibration-report.md
 */

'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');
const { SyntaxisRuntime } = require('../runtime/js/syntaxis-runtime');

const PACK_DIR = path.resolve(__dirname, '../packs/spatial-composition');
const OUTPUT_DIR = path.resolve(__dirname, '../reports');

// Canvas sizes representative of real design-engine outputs
// (slide decks, posters, social, web)
const CANVASES = [
  { name: 'slide-16:9', width: 1920, height: 1080 },
  { name: 'slide-4:3', width: 1024, height: 768 },
  { name: 'poster-portrait', width: 1080, height: 1620 },
  { name: 'social-square', width: 1080, height: 1080 },
  { name: 'web-desktop', width: 1440, height: 900 },
  { name: 'mobile', width: 390, height: 844 },
];

const SEEDS = [1, 7, 13, 42, 99];

function ensureDirs() {
  if (!fs.existsSync(OUTPUT_DIR)) fs.mkdirSync(OUTPUT_DIR, { recursive: true });
}

function main() {
  ensureDirs();
  const runtime = new SyntaxisRuntime(PACK_DIR).load();

  const entryIds = runtime.entriesIds({ includeDeprecated: false });
  console.log(`Loaded ${entryIds.length} live entries from pack ${runtime.manifest.packId} v${runtime.manifest.version}`);

  const results = {};
  const allScores = [];
  const allReports = [];

  for (const entryId of entryIds) {
    const entry = runtime.get(entryId);
    results[entryId] = {
      name: entry.name,
      techniqueIds: entry.techniqueIds,
      type: entry.derivation ? 'derived' : 'canonical',
      parents: entry.parents || [],
      scores: {},
      avgScore: 0,
      minScore: 1,
      maxScore: 0,
      avgSubMetrics: {},
    };

    let entryScores = [];

    for (const canvas of CANVASES) {
      for (const seed of SEEDS) {
        const context = { width: canvas.width, height: canvas.height, seed };
        let result;
        try {
          result = runtime.scorer(entry, context);
        } catch (e) {
          console.error(`  Scoring failed for ${entryId} on ${canvas.name} seed=${seed}: ${e.message}`);
          continue;
        }

        const score = result.score;
        const report = result.report || {};

        const key = `${canvas.name}/s${seed}`;
        results[entryId].scores[key] = {
          score: Math.round(score * 1000) / 1000,
          canvas: canvas.name,
          width: canvas.width,
          height: canvas.height,
          seed,
          report,
        };

        entryScores.push(score);
        allScores.push(score);
        allReports.push({ entryId, ...report, score, canvas: canvas.name, seed });
      }
    }

    // Compute entry-level stats
    if (entryScores.length > 0) {
      results[entryId].avgScore = Math.round((entryScores.reduce((a, b) => a + b, 0) / entryScores.length) * 1000) / 1000;
      results[entryId].minScore = Math.round(Math.min(...entryScores) * 1000) / 1000;
      results[entryId].maxScore = Math.round(Math.max(...entryScores) * 1000) / 1000;
      results[entryId].stdDev = Math.round(Math.sqrt(entryScores.reduce((s, v) => s + Math.pow(v - results[entryId].avgScore, 2), 0) / entryScores.length) * 1000) / 1000;

      // Average sub-metrics
      const metricKeys = ['coverage', 'marginSafety', 'overlap', 'roleDiversity', 'complexity', 'determinism', 'zoneCount'];
      for (const mk of metricKeys) {
        const vals = allReports.filter(r => r.entryId === entryId && r[mk] !== undefined).map(r => r[mk]);
        if (vals.length > 0) {
          results[entryId].avgSubMetrics[mk] = {
            avg: Math.round((vals.reduce((a, b) => a + b, 0) / vals.length) * 1000) / 1000,
            min: Math.min(...vals),
            max: Math.max(...vals),
          };
        }
      }
    }

    console.log(`  ${entryId}: avg=${results[entryId].avgScore} min=${results[entryId].minScore} max=${results[entryId].maxScore} std=${results[entryId].stdDev}`);
  }

  // Global stats
  const globalAvg = allScores.length > 0 ? allScores.reduce((a, b) => a + b, 0) / allScores.length : 0;
  const globalMin = allScores.length > 0 ? Math.min(...allScores) : 0;
  const globalMax = allScores.length > 0 ? Math.max(...allScores) : 0;
  const globalStd = allScores.length > 0 ? Math.sqrt(allScores.reduce((s, v) => s + Math.pow(v - globalAvg, 2), 0) / allScores.length) : 0;

  // Per-canvas stats
  const perCanvas = {};
  for (const canvas of CANVASES) {
    const canvasScores = allReports.filter(r => r.canvas === canvas.name).map(r => r.score);
    if (canvasScores.length > 0) {
      perCanvas[canvas.name] = {
        avg: Math.round((canvasScores.reduce((a, b) => a + b, 0) / canvasScores.length) * 1000) / 1000,
        min: Math.min(...canvasScores),
        max: Math.max(...canvasScores),
      };
    }
  }

  // Per-metric global stats
  const metricKeys = ['coverage', 'marginSafety', 'overlap', 'roleDiversity', 'complexity', 'determinism'];
  const metricStats = {};
  for (const mk of metricKeys) {
    const vals = allReports.filter(r => r[mk] !== undefined).map(r => r[mk]);
    if (vals.length > 0) {
      metricStats[mk] = {
        avg: Math.round((vals.reduce((a, b) => a + b, 0) / vals.length) * 1000) / 1000,
        min: Math.min(...vals),
        max: Math.max(...vals),
      };
    }
  }

  const baseline = {
    generatedAt: new Date().toISOString(),
    packId: runtime.manifest.packId,
    packVersion: runtime.manifest.version,
    entryCount: entryIds.length,
    canvasCount: CANVASES.length,
    seedCount: SEEDS.length,
    totalScoringRuns: allScores.length,
    global: {
      avg: Math.round(globalAvg * 1000) / 1000,
      min: Math.round(globalMin * 1000) / 1000,
      max: Math.round(globalMax * 1000) / 1000,
      std: Math.round(globalStd * 1000) / 1000,
    },
    perCanvas,
    perMetric: metricStats,
    promotionThreshold: runtime.manifest.governance.promotionThreshold || 0.65,
    entries: results,
  };

  // Write JSON baseline
  const jsonPath = path.join(OUTPUT_DIR, 'calibration-baseline.json');
  fs.writeFileSync(jsonPath, JSON.stringify(baseline, null, 2));
  console.log(`\nBaseline JSON: ${jsonPath}`);

  // Generate markdown report
  let md = `# Structural Scorer Calibration — Baseline Report\n\n`;
  md += `**Generated:** ${baseline.generatedAt}\n`;
  md += `**Pack:** ${baseline.packId} v${baseline.packVersion}\n`;
  md += `**Entries scored:** ${baseline.entryCount} (${CANVASES.length} canvases × ${SEEDS.length} seeds = ${baseline.totalScoringRuns} total runs)\n`;
  md += `**Promotion threshold:** ${baseline.promotionThreshold}\n\n`;

  md += `## Global Score Distribution\n\n`;
  md += `| Metric | Value |\n|---|---|\n`;
  md += `| Average | ${baseline.global.avg} |\n`;
  md += `| Min | ${baseline.global.min} |\n`;
  md += `| Max | ${baseline.global.max} |\n`;
  md += `| Std Dev | ${baseline.global.std} |\n\n`;

  md += `## Per-Canvas Score Summary\n\n`;
  md += `| Canvas | Avg | Min | Max |\n|---|---|---|---|\n`;
  for (const [canvas, stats] of Object.entries(perCanvas)) {
    md += `| ${canvas} | ${stats.avg} | ${stats.min} | ${stats.max} |\n`;
  }
  md += `\n`;

  md += `## Per-Metric Summary\n\n`;
  md += `These are the sub-metrics that compose the structural score:\n\n`;
  md += `| Metric | Avg | Min | Max | Weight |\n|---|---|---|---|---|\n`;
  const weights = { coverage: 0.20, marginSafety: 0.20, overlap: 0.20, roleDiversity: 0.15, complexity: 0.15, determinism: 0.10 };
  for (const [mk, stats] of Object.entries(metricStats)) {
    md += `| ${mk} | ${stats.avg} | ${stats.min} | ${stats.max} | ${weights[mk] || '-'} |\n`;
  }
  md += `\n`;

  md += `## Per-Entry Scores\n\n`;
  md += `| Entry | Type | Avg | Min | Max | Std |\n|---|---|---|---|---|---|\n`;
  for (const [entryId, data] of Object.entries(results)) {
    md += `| ${entryId} | ${data.type} | ${data.avgScore} | ${data.minScore} | ${data.maxScore} | ${data.stdDev} |\n`;
  }
  md += `\n`;

  md += `## Per-Entry Sub-Metric Averages\n\n`;
  for (const [entryId, data] of Object.entries(results)) {
    md += `### ${entryId} (${data.name})\n\n`;
    md += `| Metric | Avg | Min | Max |\n|---|---|---|---|\n`;
    for (const [mk, stats] of Object.entries(data.avgSubMetrics)) {
      md += `| ${mk} | ${stats.avg} | ${stats.min} | ${stats.max} |\n`;
    }
    md += `\n`;
  }

  md += `## Recommendations\n\n`;
  // Auto-generate recommendations
  const lowScorers = Object.entries(results).filter(([_, d]) => d.avgScore < baseline.promotionThreshold);
  const highScorers = Object.entries(results).filter(([_, d]) => d.avgScore >= 0.85);
  const lowMargin = Object.entries(results).filter(([_, d]) => d.avgSubMetrics.marginSafety && d.avgSubMetrics.marginSafety.avg < 0.8);
  const highOverlap = Object.entries(results).filter(([_, d]) => d.avgSubMetrics.overlap && d.avgSubMetrics.overlap.avg > 0.2);

  if (lowScorers.length > 0) {
    md += `### Below promotion threshold (${baseline.promotionThreshold})\n`;
    md += `These entries score below the current promotion threshold on average:\n\n`;
    for (const [id, d] of lowScorers) {
      md += `- **${id}** (avg: ${d.avgScore}) — investigate low sub-metrics\n`;
    }
    md += `\n`;
  }

  if (highScorers.length > 0) {
    md += `### High-scoring entries (≥0.85)\n`;
    md += `These entries consistently produce strong structural results:\n\n`;
    for (const [id, d] of highScorers) {
      md += `- **${id}** (avg: ${d.avgScore})\n`;
    }
    md += `\n`;
  }

  if (lowMargin.length > 0) {
    md += `### Margin safety concerns\n`;
    md += `These entries frequently violate safe-area margins:\n\n`;
    for (const [id, d] of lowMargin) {
      md += `- **${id}** (marginSafety avg: ${d.avgSubMetrics.marginSafety.avg})\n`;
    }
    md += `\n`;
  }

  if (highOverlap.length > 0) {
    md += `### Overlap concerns\n`;
    md += `These entries produce overlapping figures (>0.2 average overlap penalty):\n\n`;
    for (const [id, d] of highOverlap) {
      md += `- **${id}** (overlap avg: ${d.avgSubMetrics.overlap.avg})\n`;
    }
    md += `\n`;
  }

  md += `## Calibration Notes\n\n`;
  md += `- The structural scorer uses weighted sub-metrics: coverage (0.20), marginSafety (0.20), overlap penalty (0.20), roleDiversity (0.15), complexity (0.15), determinism (0.10).\n`;
  md += `- The promotion threshold of ${baseline.promotionThreshold} is the minimum score for a candidate to be staged.\n`;
  md += `- This baseline was established by running each entry across ${CANVASES.length} canvas sizes and ${SEEDS.length} seeds.\n`;
  md += `- Use this baseline to detect scorer drift and to tune the promotion threshold.\n`;
  md += `- Derived/candidate entries that score near the threshold should be reviewed carefully — small scoring changes can flip approval.\n`;

  md += `---\n`;
  md += `*Generated by scripts/calibrate-scorer.js at ${baseline.generatedAt}*\n`;

  const mdPath = path.join(OUTPUT_DIR, 'calibration-report.md');
  fs.writeFileSync(mdPath, md);
  console.log(`Report Markdown: ${mdPath}`);

  // Print summary
  console.log(`\n=== Calibration Summary ===`);
  console.log(`Entries: ${entryIds.length} | Canvases: ${CANVASES.length} | Seeds: ${SEEDS.length} | Total runs: ${allScores.length}`);
  console.log(`Global: avg=${baseline.global.avg} min=${baseline.global.min} max=${baseline.global.max} std=${baseline.global.std}`);
  console.log(`Promotion threshold: ${baseline.promotionThreshold}`);
}

main();