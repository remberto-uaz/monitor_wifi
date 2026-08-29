#!/usr/bin/env python3
"""
WiFi Channel Monitor - Detects crowded WiFi channels
Helps identify the best WiFi channel by scanning nearby networks
"""

import subprocess
import re
from collections import defaultdict
from typing import Dict, List, Tuple


class WiFiMonitor:
    """Monitor WiFi networks and analyze channel congestion."""
    
    # 2.4GHz channels and their frequencies
    CHANNEL_2GHZ = {
        1: 2412, 2: 2417, 3: 2422, 4: 2427, 5: 2432,
        6: 2437, 7: 2442, 8: 2447, 9: 2452, 10: 2457,
        11: 2462, 12: 2467, 13: 2472, 14: 2484
    }
    
    # Non-overlapping channels in 2.4GHz band
    NON_OVERLAPPING_2GHZ = [1, 6, 11]
    
    def __init__(self):
        self.networks: List[Dict] = []
        self.channel_usage: Dict[int, List[Dict]] = defaultdict(list)
    
    def scan_wifi(self, interface: str = None) -> bool:
        """
        Scan for WiFi networks using iwlist or airport command.
        
        Args:
            interface: WiFi interface name (e.g., 'wlan0', 'en0')
            
        Returns:
            True if scan successful, False otherwise
        """
        self.networks = []
        self.channel_usage = defaultdict(list)
        
        # Try Linux iwlist command
        try:
            if interface:
                cmd = ['sudo', 'iwlist', interface, 'scan']
            else:
                # Try to find available wireless interfaces
                cmd = ['sudo', 'iwlist', 'scanning']
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode == 0:
                return self._parse_iwlist_output(result.stdout)
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        # Try macOS airport command
        try:
            airport_cmd = ['/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport', '-s']
            result = subprocess.run(airport_cmd, capture_output=True, text=True, timeout=30)
            if result.returncode == 0:
                return self._parse_airport_output(result.stdout)
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        # If no real scan possible, generate sample data for demonstration
        print("⚠️  No WiFi scanning tools found. Generating sample data for demonstration.")
        self._generate_sample_data()
        return True
    
    def _parse_iwlist_output(self, output: str) -> bool:
        """Parse iwlist scan output (Linux)."""
        current_network = {}
        
        for line in output.split('\n'):
            line = line.strip()
            
            # Cell address - new network
            if line.startswith('Cell '):
                if current_network and 'ESSID' in current_network:
                    self.networks.append(current_network)
                    channel = current_network.get('Channel', 0)
                    if channel:
                        self.channel_usage[channel].append(current_network)
                current_network = {}
            
            # Address
            elif line.startswith('Address:'):
                current_network['BSSID'] = line.split(':')[1].strip()
            
            # ESSID
            elif line.startswith('ESSID:'):
                essid = line.split(':', 1)[1].strip().strip('"')
                current_network['ESSID'] = essid
            
            # Channel
            elif line.startswith('Channel:'):
                match = re.search(r'Channel[:\s]+(\d+)', line)
                if match:
                    current_network['Channel'] = int(match.group(1))
            
            # Signal level
            elif 'Signal level=' in line or 'Quality=' in line:
                match = re.search(r'Signal level[=:\s]+(-?\d+)', line)
                if match:
                    current_network['Signal'] = int(match.group(1))
                else:
                    match = re.search(r'Quality[=:\s]+(\d+)/(\d+)', line)
                    if match:
                        quality = int(match.group(1))
                        max_quality = int(match.group(2))
                        # Convert to dBm approximation
                        current_network['Signal'] = int((quality / max_quality) * -100)
            
            # Frequency
            elif line.startswith('Frequency:'):
                match = re.search(r'Frequency[:\s]+([\d.]+)', line)
                if match:
                    freq = float(match.group(1))
                    current_network['Frequency'] = freq
                    # Convert frequency to channel
                    for ch, freq_mhz in self.CHANNEL_2GHZ.items():
                        if abs(freq * 1000 - freq_mhz) < 5:
                            current_network['Channel'] = ch
                            break
        
        # Don't forget the last network
        if current_network and 'ESSID' in current_network:
            self.networks.append(current_network)
            channel = current_network.get('Channel', 0)
            if channel:
                self.channel_usage[channel].append(current_network)
        
        return len(self.networks) > 0
    
    def _parse_airport_output(self, output: str) -> bool:
        """Parse airport scan output (macOS)."""
        lines = output.strip().split('\n')
        if len(lines) < 2:
            return False
        
        # Skip header line
        for line in lines[1:]:
            parts = line.split()
            if len(parts) >= 5:
                network = {
                    'BSSID': parts[1],
                    'ESSID': parts[0],
                    'Channel': int(parts[2]),
                    'Signal': int(parts[3])
                }
                self.networks.append(network)
                self.channel_usage[network['Channel']].append(network)
        
        return len(self.networks) > 0
    
    def _generate_sample_data(self):
        """Generate sample WiFi data for demonstration."""
        sample_networks = [
            {'BSSID': '00:11:22:33:44:55', 'ESSID': 'HomeWiFi', 'Channel': 1, 'Signal': -45},
            {'BSSID': '00:11:22:33:44:56', 'ESSID': 'Neighbor1', 'Channel': 1, 'Signal': -67},
            {'BSSID': '00:11:22:33:44:57', 'ESSID': 'Neighbor2', 'Channel': 1, 'Signal': -72},
            {'BSSID': '00:11:22:33:44:58', 'ESSID': 'OfficeWiFi', 'Channel': 6, 'Signal': -50},
            {'BSSID': '00:11:22:33:44:59', 'ESSID': 'Cafe_WiFi', 'Channel': 6, 'Signal': -65},
            {'BSSID': '00:11:22:33:44:60', 'ESSID': 'GuestNetwork', 'Channel': 6, 'Signal': -70},
            {'BSSID': '00:11:22:33:44:61', 'ESSID': 'FiberOptic', 'Channel': 6, 'Signal': -55},
            {'BSSID': '00:11:22:33:44:62', 'ESSID': 'Linksys123', 'Channel': 11, 'Signal': -60},
            {'BSSID': '00:11:22:33:44:63', 'ESSID': 'Netgear5G', 'Channel': 11, 'Signal': -75},
            {'BSSID': '00:11:22:33:44:64', 'ESSID': 'AP-Test', 'Channel': 3, 'Signal': -80},
            {'BSSID': '00:11:22:33:44:65', 'ESSID': 'Router-ABC', 'Channel': 8, 'Signal': -68},
            {'BSSID': '00:11:22:33:44:66', 'ESSID': 'WiFi-Direct', 'Channel': 1, 'Signal': -85},
        ]
        
        self.networks = sample_networks
        for network in sample_networks:
            self.channel_usage[network['Channel']].append(network)
    
    def analyze_channels(self) -> Dict:
        """
        Analyze channel congestion and provide recommendations.
        
        Returns:
            Dictionary with analysis results
        """
        if not self.networks:
            return {'error': 'No networks found'}
        
        analysis = {
            'total_networks': len(self.networks),
            'channels_in_use': sorted(self.channel_usage.keys()),
            'channel_details': {},
            'recommendations': [],
            'best_channel': None,
            'crowded_channels': []
        }
        
        # Analyze each channel
        for channel in sorted(self.channel_usage.keys()):
            networks = self.channel_usage[channel]
            avg_signal = sum(n['Signal'] for n in networks) / len(networks)
            strong_signals = [n for n in networks if n['Signal'] > -60]
            
            analysis['channel_details'][channel] = {
                'network_count': len(networks),
                'networks': networks,
                'avg_signal': round(avg_signal, 1),
                'strong_signals': len(strong_signals),
                'congestion_score': self._calculate_congestion(channel, networks)
            }
            
            # Identify crowded channels
            if len(networks) >= 3 or len(strong_signals) >= 2:
                analysis['crowded_channels'].append(channel)
        
        # Find best channel (among non-overlapping channels 1, 6, 11)
        best_score = float('inf')
        for channel in self.NON_OVERLAPPING_2GHZ:
            if channel in analysis['channel_details']:
                score = analysis['channel_details'][channel]['congestion_score']
            else:
                score = 0  # Unused channel
            
            if score < best_score:
                best_score = score
                analysis['best_channel'] = channel
        
        # If all non-overlapping channels are used, find least crowded
        if analysis['best_channel'] is None:
            min_networks = float('inf')
            for channel in self.NON_OVERLAPPING_2GHZ:
                count = len(self.channel_usage.get(channel, []))
                if count < min_networks:
                    min_networks = count
                    analysis['best_channel'] = channel
        
        # Generate recommendations
        analysis['recommendations'] = self._generate_recommendations(analysis)
        
        return analysis
    
    def _calculate_congestion(self, channel: int, networks: List[Dict]) -> float:
        """
        Calculate congestion score for a channel.
        Lower score = less congested.
        """
        base_score = len(networks) * 10
        
        # Add penalty for strong signals (interference)
        strong_penalty = sum(1 for n in networks if n['Signal'] > -60) * 5
        
        # Add penalty for overlapping channels (2.4GHz)
        overlap_penalty = 0
        for adjacent in [channel - 1, channel + 1, channel - 2, channel + 2]:
            if adjacent in self.channel_usage:
                overlap_penalty += len(self.channel_usage[adjacent]) * 3
        
        return base_score + strong_penalty + overlap_penalty
    
    def _generate_recommendations(self, analysis: Dict) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []
        
        if analysis['total_networks'] == 0:
            return ["No WiFi networks detected."]
        
        # Check for crowded channels
        if analysis['crowded_channels']:
            crowded_str = ', '.join(map(str, analysis['crowded_channels']))
            recommendations.append(f"⚠️  Crowded channels detected: {crowded_str}")
        
        # Recommend best channel
        if analysis['best_channel']:
            recommendations.append(
                f"✅ Recommended channel: {analysis['best_channel']} "
                f"(one of the non-overlapping channels 1, 6, 11)"
            )
        
        # Check for too many networks on same channel
        for channel, details in analysis['channel_details'].items():
            if details['network_count'] >= 4:
                recommendations.append(
                    f"🔴 Channel {channel} has {details['network_count']} networks - "
                    "consider switching if you're on this channel"
                )
        
        # General advice
        if len(analysis['channels_in_use']) > 5:
            recommendations.append(
                "💡 Your area has many WiFi networks. Consider using 5GHz band if available."
            )
        
        if not recommendations:
            recommendations.append("WiFi environment looks good!")
        
        return recommendations
    
    def display_results(self, analysis: Dict):
        """Display analysis results in a formatted way."""
        print("\n" + "="*60)
        print("           WiFi CHANNEL ANALYSIS REPORT")
        print("="*60)
        
        if 'error' in analysis:
            print(f"\n❌ Error: {analysis['error']}")
            return
        
        print(f"\n📊 Total Networks Found: {analysis['total_networks']}")
        print(f"📡 Channels in Use: {', '.join(map(str, analysis['channels_in_use']))}")
        
        print("\n" + "-"*60)
        print("CHANNEL DETAILS:")
        print("-"*60)
        
        for channel in sorted(analysis['channel_details'].keys()):
            details = analysis['channel_details'][channel]
            congestion_indicator = "🔴" if details['congestion_score'] > 30 else "🟡" if details['congestion_score'] > 15 else "🟢"
            
            print(f"\n{congestion_indicator} Channel {channel}:")
            print(f"   Networks: {details['network_count']}")
            print(f"   Avg Signal: {details['avg_signal']} dBm")
            print(f"   Strong Signals: {details['strong_signals']}")
            print(f"   Congestion Score: {details['congestion_score']}")
            
            # List networks on this channel
            for network in details['networks']:
                signal_bar = "█" * max(1, (network['Signal'] + 100) // 10)
                print(f"      • {network['ESSID']:<20} Signal: {signal_bar} ({network['Signal']} dBm)")
        
        print("\n" + "-"*60)
        print("RECOMMENDATIONS:")
        print("-"*60)
        for rec in analysis['recommendations']:
            print(f"  {rec}")
        
        if analysis['best_channel']:
            print(f"\n🏆 BEST CHANNEL: {analysis['best_channel']}")
        
        print("\n" + "="*60)
        
        # Visual channel map
        print("\nCHANNEL VISUALIZATION (2.4GHz Band):")
        print("-"*60)
        for ch in range(1, 15):
            bar_length = len(self.channel_usage.get(ch, []))
            bar = "█" * bar_length if bar_length > 0 else "·"
            marker = "← RECOMMENDED" if ch == analysis.get('best_channel') else ""
            print(f"  Ch {ch:2d}: {bar:<10} ({bar_length} networks) {marker}")
        
        print("\n" + "="*60)


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='WiFi Channel Monitor - Detect crowded WiFi channels',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                    # Scan with default interface
  %(prog)s -i wlan0          # Scan using wlan0 interface
  %(prog)s --help            # Show this help message

Note: Requires root/sudo privileges for WiFi scanning on most systems.
      On macOS, uses the airport utility.
      On Linux, uses iwlist command.
        """
    )
    
    parser.add_argument(
        '-i', '--interface',
        help='WiFi interface name (e.g., wlan0, en0)'
    )
    
    args = parser.parse_args()
    
    print("🔍 WiFi Channel Monitor")
    print("Scanning for WiFi networks...\n")
    
    monitor = WiFiMonitor()
    
    if monitor.scan_wifi(args.interface):
        analysis = monitor.analyze_channels()
        monitor.display_results(analysis)
    else:
        print("❌ Failed to scan WiFi networks.")
        print("Make sure you have:")
        print("  - WiFi enabled")
        print("  - Necessary permissions (try running with sudo)")
        print("  - Wireless scanning tools installed (iwlist on Linux)")


if __name__ == '__main__':
    main()
