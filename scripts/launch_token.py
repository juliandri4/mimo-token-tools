#!/usr/bin/env python3
"""
Token Launcher Script - Deploy new tokens on MiMo Chain
"""

import asyncio
import argparse
import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from launcher import TokenLauncher, LaunchConfig
from config import get_config


async def main():
    parser = argparse.ArgumentParser(description="Deploy tokens on MiMo Chain")
    parser.add_argument("--chain", default="mimo", help="Chain name (mimo, ethereum, bsc)")
    parser.add_argument("--name", required=True, help="Token name")
    parser.add_argument("--symbol", required=True, help="Token symbol")
    parser.add_argument("--supply", type=float, required=True, help="Total supply")
    parser.add_argument("--decimals", type=int, default=18, help="Token decimals")
    parser.add_argument("--estimate", action="store_true", help="Estimate deployment cost only")
    parser.add_argument("--burnable", action="store_true", default=True, help="Enable burning")
    parser.add_argument("--mintable", action="store_true", default=True, help="Enable minting")
    parser.add_argument("--pausable", action="store_true", default=True, help="Enable pausing")
    parser.add_argument("--anti-whale", action="store_true", default=True, help="Enable anti-whale")
    parser.add_argument("--tax", type=float, default=2.0, help="Tax percentage (0-10)")
    
    args = parser.parse_args()
    
    # Load config
    config = get_config()
    
    # Initialize launcher
    launcher = TokenLauncher(args.chain)
    
    # Check connection
    if not launcher.is_connected():
        print(f"❌ Not connected to {args.chain} chain")
        print(f"   RPC URL: {launcher.rpc_url}")
        return
    
    # Check wallet
    if not launcher.wallet_address:
        print("❌ Wallet not configured")
        print("   Set WALLET_PRIVATE_KEY in .env file")
        return
    
    wallet_info = launcher.get_wallet_info()
    print(f"✅ Connected to {args.chain} chain")
    print(f"   Wallet: {wallet_info['address']}")
    print(f"   Balance: {wallet_info['balance_eth']:.4f} {args.chain.upper()}")
    print()
    
    # Create launch config
    launch_config = LaunchConfig(
        name=args.name,
        symbol=args.symbol,
        supply=args.supply,
        decimals=args.decimals,
        burnable=args.burnable,
        mintable=args.mintable,
        pausable=args.pausable,
        anti_whale=args.anti_whale,
        tax_percentage=args.tax
    )
    
    print(f"📋 Token Configuration:")
    print(f"   Name: {launch_config.name}")
    print(f"   Symbol: {launch_config.symbol}")
    print(f"   Supply: {launch_config.supply:,.0f}")
    print(f"   Decimals: {launch_config.decimals}")
    features = []
    if launch_config.burnable:
        features.append('Burnable')
    if launch_config.mintable:
        features.append('Mintable')
    if launch_config.pausable:
        features.append('Pausable')
    if launch_config.anti_whale:
        features.append('Anti-whale')
    print(f"   Features: {', '.join(features) if features else 'None'}")
    print(f"   Tax: {launch_config.tax_percentage}%")
    print()
    
    if args.estimate:
        # Estimate cost only
        print("💰 Estimating deployment cost...")
        estimate = await launcher.estimate_deployment_cost(launch_config)
        
        if "error" in estimate:
            print(f"❌ Error: {estimate['error']}")
            return
        
        print(f"   Gas Limit: {estimate['gas_limit']:,}")
        print(f"   Gas Price: {estimate['gas_price_gwei']:.2f} Gwei")
        print(f"   Estimated Cost: {estimate['deployment_cost_eth']:.6f} {args.chain.upper()}")
        print(f"   Wallet Balance: {estimate['wallet_balance_eth']:.6f} {args.chain.upper()}")
        
        if estimate['sufficient_balance']:
            print("   ✅ Sufficient balance for deployment")
        else:
            print("   ❌ Insufficient balance for deployment")
    
    else:
        # Deploy token
        print("🚀 Deploying token...")
        print("   This may take a few minutes...\n")
        
        result = await launcher.deploy(launch_config)
        
        if result.success:
            print("✅ Token deployed successfully!")
            print(f"   Contract Address: {result.contract_address}")
            print(f"   Transaction Hash: {result.transaction_hash}")
            print(f"   Gas Used: {result.gas_used:,}")
            print(f"   Deployment Cost: {result.deployment_cost:.6f} {args.chain.upper()}")
            
            if result.token_info:
                print(f"\n📊 Token Information:")
                print(f"   Name: {result.token_info.get('name', 'N/A')}")
                print(f"   Symbol: {result.token_info.get('symbol', 'N/A')}")
                print(f"   Decimals: {result.token_info.get('decimals', 'N/A')}")
                print(f"   Total Supply: {result.token_info.get('total_supply', 0):,.0f}")
            
            # Save deployment info
            deployment_info = {
                'chain': args.chain,
                'contract_address': result.contract_address,
                'transaction_hash': result.transaction_hash,
                'gas_used': result.gas_used,
                'deployment_cost': result.deployment_cost,
                'token_config': {
                    'name': launch_config.name,
                    'symbol': launch_config.symbol,
                    'supply': launch_config.supply,
                    'decimals': launch_config.decimals
                },
                'token_info': result.token_info
            }
            
            timestamp = asyncio.get_event_loop().time()
            filename = f"exports/deployment_{args.symbol}_{int(timestamp)}.json"
            Path(filename).parent.mkdir(parents=True, exist_ok=True)
            
            with open(filename, 'w') as f:
                json.dump(deployment_info, f, indent=2)
            
            print(f"\n💾 Deployment info saved to: {filename}")
            
            # Print explorer link
            chain_config = config.get_chain_config(args.chain)
            explorer = chain_config.get('explorer', 'https://scan.mimo.com')
            print(f"\n🔗 View on explorer: {explorer}/token/{result.contract_address}")
            
        else:
            print(f"❌ Deployment failed: {result.error}")
            if result.transaction_hash:
                print(f"   Transaction Hash: {result.transaction_hash}")


if __name__ == "__main__":
    asyncio.run(main())