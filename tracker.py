#!/usr/bin/env python3
"""
Claude Code Performance Tracker
Monitors Claude Code Opus 4.5 performance on SWE-Bench-Pro tasks with statistical degradation detection.
"""

import requests
import json
import re
import statistics
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import matplotlib.pyplot as plt
import pandas as pd
from scipy import stats
import numpy as np

class ClaudeTracker:
    def __init__(self):
        self.base_url = "https://marginlab.ai/trackers/claude-code/"
        self.data_cache = None
        
    def fetch_performance_data(self) -> Dict:
        """Fetch real performance data from Marginlab's Claude tracker."""
        try:
            response = requests.get(self.base_url, timeout=10)
            response.raise_for_status()
            
            # Extract data from embedded JavaScript
            html_content = response.text
            
            # Find the daily chart data
            daily_pattern = r'const dailyChartData = (\[.*?\]);'
            daily_match = re.search(daily_pattern, html_content, re.DOTALL)
            
            # Find the weekly chart data  
            weekly_pattern = r'const weeklyChartData = (\[.*?\]);'
            weekly_match = re.search(weekly_pattern, html_content, re.DOTALL)
            
            # Extract baseline and threshold
            baseline_pattern = r'const baselinePercent = ([0-9.]+);'
            threshold_pattern = r'const dailyThresholdPercent = ([0-9.]+);'
            
            baseline_match = re.search(baseline_pattern, html_content)
            threshold_match = re.search(threshold_pattern, html_content)
            
            if not all([daily_match, weekly_match, baseline_match, threshold_match]):
                raise ValueError("Could not extract required data from page")
                
            daily_data = json.loads(daily_match.group(1))
            weekly_data = json.loads(weekly_match.group(1))
            baseline = float(baseline_match.group(1))
            threshold = float(threshold_match.group(1))
            
            return {
                'daily': daily_data,
                'weekly': weekly_data,
                'baseline': baseline,
                'threshold': threshold,
                'last_updated': datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"Error fetching data: {e}")
            return self._get_fallback_data()
    
    def _get_fallback_data(self) -> Dict:
        """Fallback data in case of fetch failure."""
        return {
            'daily': [],
            'weekly': [],
            'baseline': 58.0,
            'threshold': 14.0,
            'last_updated': datetime.now().isoformat(),
            'error': 'Failed to fetch live data'
        }
    
    def analyze_degradation(self, data: List[Dict]) -> Dict:
        """Statistical analysis for performance degradation detection."""
        if len(data) < 2:
            return {'degradation_detected': False, 'reason': 'Insufficient data'}
            
        recent_rates = [item['passRate'] for item in data[-7:]]  # Last week
        baseline = data[0].get('baseline', 58.0) if 'baseline' in data[0] else 58.0
        
        # Perform one-sample t-test against baseline
        t_stat, p_value = stats.ttest_1samp(recent_rates, baseline)
        
        # Check for statistically significant degradation (p < 0.05)
        degradation_detected = p_value < 0.05 and t_stat < 0
        
        mean_recent = statistics.mean(recent_rates)
        std_recent = statistics.stdev(recent_rates) if len(recent_rates) > 1 else 0
        
        return {
            'degradation_detected': degradation_detected,
            'p_value': p_value,
            't_statistic': t_stat,
            'recent_mean': mean_recent,
            'recent_std': std_recent,
            'baseline': baseline,
            'performance_drop': baseline - mean_recent,
            'confidence': 1 - p_value
        }
    
    def generate_report(self) -> Dict:
        """Generate comprehensive performance report."""
        data = self.fetch_performance_data()
        
        if not data['daily']:
            return {'error': 'No data available'}
        
        # Calculate current metrics
        latest_daily = data['daily'][-1] if data['daily'] else {}
        latest_weekly = data['weekly'][-1] if data['weekly'] else {}
        
        # Degradation analysis
        degradation_analysis = self.analyze_degradation(data['daily'])
        
        # Performance trends
        daily_rates = [item['passRate'] for item in data['daily']]
        trend = 'improving' if len(daily_rates) >= 2 and daily_rates[-1] > daily_rates[-2] else 'declining'
        
        # Statistical summary
        if daily_rates:
            performance_stats = {
                'mean': statistics.mean(daily_rates),
                'median': statistics.median(daily_rates),
                'std_dev': statistics.stdev(daily_rates) if len(daily_rates) > 1 else 0,
                'min': min(daily_rates),
                'max': max(daily_rates),
                'range': max(daily_rates) - min(daily_rates)
            }
        else:
            performance_stats = {}
        
        return {
            'summary': {
                'status': 'degradation_detected' if degradation_analysis.get('degradation_detected') else 'normal',
                'latest_daily_rate': latest_daily.get('passRate', 0),
                'latest_weekly_rate': latest_weekly.get('passRate', 0),
                'baseline': data.get('baseline', 58.0),
                'trend': trend
            },
            'degradation_analysis': degradation_analysis,
            'performance_stats': performance_stats,
            'raw_data': data,
            'last_updated': data.get('last_updated')
        }
    
    def create_visualization(self, save_path: str = 'claude_performance.png'):
        """Create performance visualization charts."""
        data = self.fetch_performance_data()
        
        if not data['daily']:
            print("No data available for visualization")
            return
        
        # Create figure with subplots
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
        fig.suptitle('Claude Code Opus 4.5 Performance Tracker', fontsize=16, fontweight='bold')
        
        # Daily performance chart
        daily_df = pd.DataFrame(data['daily'])
        daily_df['date'] = pd.to_datetime(daily_df['date'])
        
        ax1.plot(daily_df['date'], daily_df['passRate'], 'o-', color='orange', linewidth=2, markersize=4)
        ax1.axhline(y=data['baseline'], color='gray', linestyle='--', alpha=0.7, label=f'Baseline ({data["baseline"]:.1f}%)')
        ax1.fill_between(daily_df['date'], 
                        data['baseline'] - data['threshold'], 
                        data['baseline'] + data['threshold'], 
                        alpha=0.2, color='gray', label='Significance threshold')
        
        ax1.set_title('Daily Pass Rate Trend')
        ax1.set_ylabel('Pass Rate (%)')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Weekly performance chart
        if data['weekly']:
            weekly_df = pd.DataFrame(data['weekly'])
            weekly_df['startDate'] = pd.to_datetime(weekly_df['startDate'])
            
            ax2.plot(weekly_df['startDate'], weekly_df['passRate'], 's-', color='darkorange', linewidth=2, markersize=6)
            ax2.axhline(y=data['baseline'], color='gray', linestyle='--', alpha=0.7, label=f'Baseline ({data["baseline"]:.1f}%)')
            
            ax2.set_title('Weekly Aggregated Pass Rate')
            ax2.set_ylabel('Pass Rate (%)')
            ax2.set_xlabel('Date')
            ax2.legend()
            ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        print(f"Visualization saved to {save_path}")
        return save_path


def main():
    """Main function to demonstrate the tracker functionality."""
    tracker = ClaudeTracker()
    
    print("🔍 Claude Code Performance Tracker")
    print("=" * 50)
    
    # Generate comprehensive report
    report = tracker.generate_report()
    
    if 'error' in report:
        print(f"❌ Error: {report['error']}")
        return
    
    # Display summary
    summary = report['summary']
    print(f"\n📊 Current Status: {summary['status'].upper()}")
    print(f"📈 Latest Daily Rate: {summary['latest_daily_rate']:.1f}%")
    print(f"📈 Latest Weekly Rate: {summary['latest_weekly_rate']:.1f}%")
    print(f"🎯 Baseline: {summary['baseline']:.1f}%")
    print(f"📉 Trend: {summary['trend']}")
    
    # Display degradation analysis
    deg_analysis = report['degradation_analysis']
    print(f"\n🚨 Degradation Analysis:")
    print(f"   Detected: {'YES' if deg_analysis.get('degradation_detected') else 'NO'}")
    if deg_analysis.get('p_value'):
        print(f"   P-value: {deg_analysis['p_value']:.4f}")
        print(f"   Confidence: {deg_analysis.get('confidence', 0):.1%}")
        print(f"   Performance Drop: {deg_analysis.get('performance_drop', 0):.1f}%")
    
    # Display performance statistics
    stats = report['performance_stats']
    if stats:
        print(f"\n📈 Performance Statistics (30-day):")
        print(f"   Mean: {stats['mean']:.1f}%")
        print(f"   Std Dev: {stats['std_dev']:.1f}%")
        print(f"   Range: {stats['min']:.1f}% - {stats['max']:.1f}%")
    
    # Create visualization
    print(f"\n📊 Generating visualization...")
    viz_path = tracker.create_visualization()
    
    # Export raw data
    with open('claude_performance_data.json', 'w') as f:
        json.dump(report['raw_data'], f, indent=2)
    print(f"💾 Raw data exported to claude_performance_data.json")
    
    print(f"\n✅ Analysis complete! Last updated: {report['last_updated']}")


if __name__ == "__main__":
    main()