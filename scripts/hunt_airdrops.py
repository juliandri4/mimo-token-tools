#!/usr/bin/env python3
"""
Airdrop Hunter Script - Monitor and claim airdrops on MiMo Chain
"""

import asyncio
import argparse
import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from hunter import AirdropHunter
from config import get_config


async def main():
    parser = argparse.ArgumentParser(description="Airdrop Hunter for MiMo Chain")
    parser.add_argument("--chain", default="mimo", help="Chain name (mimo, ethereum, bsc)")
    parser.add_argument("--monitor", action="store_true", help="Monitor airdrops continuously")
    parser.add_argument("--check", help="Check eligibility for specific airdrop ID")
    parser.add_argument("--claim", help="Claim specific airdrop by ID")
    parser.add_argument("--limit", type=int, default=10, help="Maximum airdrops to find")
    parser.add_argument("--export", choices=["json", "csv"], help="Export format")
    parser.add_argument("--output", help="Output file path")
    
    args = parser.parse_args()
    
    # Load config
    config = get_config()
    
    # Initialize hunter
    hunter = AirdropHunter(args.chain)
    
    # Check connection
    if not hunter.w3.is_connected():
        print(f"❌ Not connected to {args.chain} chain")
        print(f"   RPC URL: {hunter.rpc_url}")
        return
    
    print(f"✅ Connected to {args.chain} chain")
    if hunter.wallet_address:
        print(f"   Wallet: {hunter.wallet_address}")
    else:
        print("   ⚠️  Wallet not configured (set WALLET_PRIVATE_KEY in .env)")
    print()
    
    try:
        if args.check:
            # Check eligibility for specific airdrop
            print(f"🔍 Checking eligibility for airdrop: {args.check}")
            eligibility = await hunter.check_eligibility(args.check)
            
            if "error" in eligibility:
                print(f"❌ Error: {eligibility['error']}")
            else:
                print(f"\n📋 Eligibility Check Results:")
                print(f"   Airdrop: {eligibility['airdrop_id']}")
                print(f"   Eligible: {'✅ Yes' if eligibility['eligible'] else '❌ No'}")
                print(f"   Quality Score: {eligibility.get('quality_score', 'N/A')}/100")
                
                if eligibility.get('reasons'):
                    print(f"   Reasons:")
                    for reason in eligibility['reasons']:
                        print(f"     • {reason}")
                
                if eligibility.get('details'):
                    print(f"   Details:")
                    for key, value in eligibility['details'].items():
                        print(f"     {key}: {value}")
        
        elif args.claim:
            # Claim specific airdrop
            print(f"🎯 Claiming airdrop: {args.claim}")
            
            if not hunter.private_key:
                print("❌ Cannot claim: Private key not configured")
                return
            
            result = await hunter.claim(args.claim)
            
            if result.success:
                print("✅ Airdrop claimed successfully!")
                print(f"   Transaction Hash: {result.transaction_hash}")
                print(f"   Amount Claimed: {result.amount_claimed}")
                print(f"   Gas Used: {result.gas_used:,}")
            else:
                print(f"❌ Claim failed: {result.error}")
                if result.transaction_hash:
                    print(f"   Transaction Hash: {result.transaction_hash}")
        
        elif args.monitor:
            # Continuous monitoring
            print(f"📡 Starting airdrop monitor...")
            print("   Press Ctrl+C to stop\n")
            
            async def callback(airdrops):
                print(f"\n🔔 Found {len(airdrops)} airdrop(s)!")
                for airdrop in airdrops:
                    quality_emoji = "🟢" if airdrop.quality_score >= 70 else "🟡" if airdrop.quality_score >= 40 else "🔴"
                    print(f"  {quality_emoji} {airdrop.name} ({airdrop.token_symbol})")
                    print(f"     Score: {airdrop.quality_score}/100")
                    print(f"     Tags: {', '.join(airdrop.tags) if airdrop.tags else 'None'}")
                    print()
            
            await hunter.monitor_airdrops(callback)
        
        else:
            # Find airdrop opportunities
            print(f"🔍 Searching for airdrop opportunities (limit: {args.limit})...")
            opportunities = await hunter.find_opportunities(args.limit)
            
            if opportunities:
                print(f"\n✅ Found {len(opportunities)} airdrop opportunities:\n")
                
                for i, airdrop in enumerate(opportunities, 1):
                    quality_emoji = "🟢" if airdrop.quality_score >= 70 else "🟡" if airdrop.quality_score >= 40 else "🔴"
                    print(f"{i}. {quality_emoji} {airdrop.name}")
                    print(f"   Token: {airdrop.token_symbol} ({airdrop.token_name})")
                    print(f"   Contract: {airdrop.contract_address}")
                    print(f"   Score: {airdrop.quality_score}/100")
                    print(f"   Active: {'✅' if airdrop.is_active else '❌'}")
                    if airdrop.tags:
                        print(f"   Tags: {', '.join(airdrop.tags)}")
                    print(f"   Criteria: {', '.join(airdrop.eligibility_criteria)}")
                    print()
                
                # Export if requested
                if args.export:
                    output_path = args.output or f"exports/airdrops_{hunter.chain}.{args.export}"
                    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
                    
                    if args.export == "json":
                        data = [a.to_dict() for a in opportunities]
                        with open(output_path, 'w') as f:
                            json.dump(data, f, indent=2)
                    
                    print(f"💾 Exported to: {output_path}")
            else:
                print("❌ No airdrop opportunities found")
            
            # Print summary
            summary = hunter.get_airdrop_summary()
            print(f"\n📊 Summary:")
            print(f"   Total: {summary['total']}")
            print(f"   Active: {summary['active']}")
            print(f"   High Quality: {summary['high_quality']}")
    
    except KeyboardInterrupt:
        print("\n👋 Hunter stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    asyncio.run(main())