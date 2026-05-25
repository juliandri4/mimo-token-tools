"""
Configuration management for MiMo Token Tools
"""

import os
import yaml
from pathlib import Path
from typing import Any, Dict, Optional
from dotenv import load_dotenv


class Config:
    """Configuration manager for MiMo Token Tools"""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration manager
        
        Args:
            config_path: Path to config.yaml file (optional)
        """
        # Load environment variables
        load_dotenv()
        
        # Determine config path
        if config_path is None:
            self.config_path = Path(__file__).parent.parent / "config.yaml"
        else:
            self.config_path = Path(config_path)
        
        # Load YAML config
        self._config = self._load_yaml_config()
        
        # Create data directories if they don't exist
        self._create_directories()
    
    def _load_yaml_config(self) -> Dict[str, Any]:
        """Load YAML configuration file"""
        try:
            with open(self.config_path, 'r') as f:
                return yaml.safe_load(f) or {}
        except FileNotFoundError:
            print(f"Warning: Config file not found at {self.config_path}")
            return {}
        except yaml.YAMLError as e:
            print(f"Error parsing YAML config: {e}")
            return {}
    
    def _create_directories(self):
        """Create necessary directories"""
        dirs_to_create = [
            "data",
            "logs",
            "backups",
            "exports"
        ]
        
        base_dir = self.config_path.parent
        for dir_name in dirs_to_create:
            dir_path = base_dir / dir_name
            dir_path.mkdir(exist_ok=True)
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation
        
        Args:
            key: Configuration key (e.g., "scanner.interval_seconds")
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        # First try environment variable
        env_key = key.upper().replace(".", "_")
        env_value = os.getenv(env_key)
        if env_value is not None:
            return self._parse_env_value(env_value)
        
        # Then try YAML config
        keys = key.split(".")
        value = self._config
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default
        
        return value if value is not None else default
    
    def _parse_env_value(self, value: str) -> Any:
        """Parse environment variable value to appropriate type"""
        # Boolean
        if value.lower() in ('true', 'false'):
            return value.lower() == 'true'
        
        # Integer
        try:
            return int(value)
        except ValueError:
            pass
        
        # Float
        try:
            return float(value)
        except ValueError:
            pass
        
        # String
        return value
    
    def get_chain_config(self, chain: str = "mimo") -> Dict[str, Any]:
        """
        Get chain-specific configuration
        
        Args:
            chain: Chain name (mimo, ethereum, bsc)
            
        Returns:
            Chain configuration dictionary
        """
        return self.get(f"chains.{chain}", {})
    
    def get_scanner_config(self) -> Dict[str, Any]:
        """Get scanner configuration"""
        return self.get("scanner", {})
    
    def get_launcher_config(self) -> Dict[str, Any]:
        """Get launcher configuration"""
        return self.get("launcher", {})
    
    def get_airdrop_config(self) -> Dict[str, Any]:
        """Get airdrop hunter configuration"""
        return self.get("airdrop_hunter", {})
    
    def get_api_config(self) -> Dict[str, Any]:
        """Get API configuration"""
        return self.get("api", {})
    
    def get_security_config(self) -> Dict[str, Any]:
        """Get security configuration"""
        return self.get("security", {})
    
    @property
    def rpc_url(self) -> str:
        """Get default chain RPC URL"""
        return self.get("chains.mimo.rpc_url", "https://rpc.mimo.com")
    
    @property
    def chain_id(self) -> int:
        """Get default chain ID"""
        return self.get("chains.mimo.chain_id", 1001)
    
    @property
    def private_key(self) -> Optional[str]:
        """Get wallet private key from environment"""
        return os.getenv("WALLET_PRIVATE_KEY")
    
    @property
    def wallet_address(self) -> Optional[str]:
        """Get wallet address from environment"""
        return os.getenv("WALLET_ADDRESS")
    
    def validate(self) -> bool:
        """
        Validate configuration
        
        Returns:
            True if configuration is valid
        """
        required_keys = [
            "chains.mimo.rpc_url",
            "chains.mimo.chain_id"
        ]
        
        for key in required_keys:
            if self.get(key) is None:
                print(f"Missing required configuration: {key}")
                return False
        
        # Check private key
        if not self.private_key:
            print("Warning: WALLET_PRIVATE_KEY not set in environment")
        
        return True
    
    def __str__(self) -> str:
        """String representation of config"""
        return f"Config(path={self.config_path}, valid={self.validate()})"
    
    def __repr__(self) -> str:
        return self.__str__()


# Global config instance
_config = None


def get_config(config_path: Optional[str] = None) -> Config:
    """Get global config instance"""
    global _config
    if _config is None:
        _config = Config(config_path)
    return _config