# Claude Performance Monitor

A Python tool that tracks Claude Code Opus 4.5 performance degradation using real data from Marginlab's benchmarking system.

## What it does

Monitors daily Claude Code performance on SWE-Bench-Pro tasks, detects statistically significant performance degradation (p < 0.05), and generates comprehensive reports with visualizations. Uses live data scraped from marginlab.ai's Claude tracker dashboard.

## Setup

```bash
pip install -r requirements.txt
python tracker.py
```

## Usage

The script fetches real performance data and generates:
- Statistical degradation analysis
- Performance trend charts
- Raw data export (JSON)
- Comprehensive status report

Key metrics monitored:
- Daily pass rates on SWE-Bench-Pro tasks
- Statistical significance testing vs baseline (58%)
- 95% confidence intervals
- Performance trend analysis

## Source

Based on: https://marginlab.ai/trackers/claude-code/
HackerNews discussion: https://news.ycombinator.com/item?id=XXXXX