#!/usr/bin/env python3
"""
Token Scanner Script - Scan for new tokens on MiMo Chain
"""

import asyncio
import argparse
import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from scanner import TokenScanner
from config import get_config


async def main():
    parser = argparse.ArgumentParser(description="Scan for new tokens on MiMo Chain")
    parser.add_argument("--chain", default="mimo", help="Chain name (mimo, ethereum, bsc)")
    parser.add_argument("--limit", type=int, default=10, help="Maximum tokens to scan")
    parser.add_argument("--interval", type=int, default=60, help="Scan interval in seconds")
    parser.add_argument("--contract", help="Specific contract address to analyze")
    parser.add_argument("--export", choices=["json", "csv"], help="Export format")
    parser.add_argument("--output", help="Output file path")
    parser.add_argument("--continuous", action="store_true", help="Run continuous scanning")
    
    args = parser.parse_args()
    
    # Load config
    config = get_config()
    
    # Initialize scanner
    scanner = TokenScanner(args.chain)
    
    # Check connection
    if not scanner.is_connected():
        print(f"❌ Not connected to {args.chain} chain")
        print(f"   RPC URL: {scanner.rpc_url}")
        return
    
    chain_info = scanner.get_chain_info()
    print(f"✅ Connected to {chain_info['chain']} chain")
    print(f"   Chain ID: {chain_info['chain_id']}")
    print(f"   Latest Block: {chain_info['latest_block']}")
    print()
    
    try:
        if args.contract:
            # Analyze specific contract
            print(f"🔍 Analyzing contract: {args.contract}")
            token_info = await scanner.analyze_token(args.contract)
            
            if token_info:
                print("\n📊 Token Analysis:")
                print(f"   Name: {token_info.name}")
                print(f"   Symbol: {token_info.symbol}")
                print(f"   Decimals: {token_info.decimals}")
                print(f"   Total Supply: {token_info.total_supply:,.2f}")
                print(f"   Holder Count: {token_info.holder_count}")
                print(f"   Verified: {'✅' if token_info.is_verified else '❌'}")
                print(f"   Proxy: {'✅' if token_info.has_proxy else '❌'}")
                print(f"   Quality Score: {token_info.quality_score}/100")
                print(f"   Tags: {', '.join(token_info.tags) if token_info.tags else 'None'}")
                
                # Export if requested
                if args.export:
                    output_path = args.output or f"exports/token_{args.contract[-8:]}.{args.export}"
                    await scanner.export_tokens([token_info], args.export, output_path)
                    print(f"\n💾 Exported to: {output_path}")
            else:
                print("❌ Could not analyze token")
        
        elif args.continuous:
            # Continuous scanning
            print(f"🔄 Starting continuous scan (interval: {args.interval}s)")
            print("   Press Ctrl+C to stop\n")
            
            scan_count = 0
            while True:
                scan_count += 1
                print(f"--- Scan #{scan_count} ---")
                
                tokens = await scanner.scan_new_tokens(args.limit)
                
                if tokens:
                    print(f"Found {len(tokens)} tokens:")
                    for i, token in enumerate(tokens, 1):
                        quality_emoji = "🟢" if token.quality_score >= 70 else "🟡" if token.quality_score >= 40 else "🔴"
                        print(f"  {i}. {quality_emoji} {token.symbol} - {token.name}")
                        print(f"     Supply: {token.total_supply:,.0f} | Score: {token.quality_score}/100")
                        if token.tags:
                            print(f"     Tags: {', '.join(token.tags)}")
                else:
                    print("No new tokens found")
                
                print()
                await asyncio.sleep(args.interval)
        
        else:
            # Single scan
            print(f"🔍 Scanning for new tokens (limit: {args.limit})...")
            tokens = await scanner.scan_new_tokens(args.limit)
            
            if tokens:
                print(f"\n✅ Found {len(tokens)} tokens:\n")
                
                for i, token in enumerate(tokens, 1):
                    quality_emoji = "🟢" if token.quality_score >= 70 else "🟡" if token.quality_score >= 40 else "🔴"
                    print(f"{i}. {quality_emoji} {token.symbol} - {token.name}")
                    print(f"   Address: {token.address}")
                    print(f"   Supply: {token.total_supply:,.0f}")
                    print(f"   Holders: {token.holder_count}")
                    print(f"   Score: {token.quality_score}/100")
                    if token.tags:
                        print(f"   Tags: {', '.join(token.tags)}")
                    print()
                
                # Export if requested
                if args.export:
                    output_path = args.output or f"exports/tokens_{scanner.chain}.{args.export}"
                    await scanner.export_tokens(tokens, args.export, output_path)
                    print(f"💾 Exported to: {output_path}")
            else:
                print("❌ No new tokens found")
    
    except KeyboardInterrupt:
        print("\n👋 Scanner stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    asyncio.run(main())