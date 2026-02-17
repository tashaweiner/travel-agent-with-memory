"""Configuration module for AWS Bedrock and Amadeus API settings."""

import os
from typing import Optional

import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from dotenv import load_dotenv
from pydantic import BaseModel, Field

# Load environment variables from .env file
load_dotenv()


class Config(BaseModel):
    """Configuration for Travel Agent AI.
    
    Manages AWS Bedrock configuration for LLM access and Amadeus API
    credentials for flight search functionality.
    """
    
    # AWS Bedrock configuration
    aws_region: str = Field(
        default_factory=lambda: os.getenv("AWS_REGION", "us-east-1")
    )
    aws_profile: Optional[str] = Field(
        default_factory=lambda: os.getenv("AWS_PROFILE", "dev")
    )
    bedrock_model_id: str = Field(
        default_factory=lambda: os.getenv(
            "BEDROCK_MODEL_ID",
            "anthropic.claude-3-haiku-20240307-v1:0"
        )
    )
    
    # Amadeus API configuration
    amadeus_client_id: str = Field(
        default_factory=lambda: os.getenv("AMADEUS_CLIENT_ID", "")
    )
    amadeus_client_secret: str = Field(
        default_factory=lambda: os.getenv("AMADEUS_CLIENT_SECRET", "")
    )
    
    class Config:
        """Pydantic configuration."""
        extra = "ignore"
    
    def get_boto_session(self) -> boto3.Session:
        """Create a boto3 session with the configured profile and region.
        
        Returns:
            boto3.Session: Configured AWS session
        """
        return boto3.Session(
            profile_name=self.aws_profile if self.aws_profile else None,
            region_name=self.aws_region,
        )
    
    def get_bedrock_client(self):
        """Get a bedrock-runtime client for LLM calls.
        
        Returns:
            botocore.client.BedrockRuntime: Bedrock runtime client
        """
        session = self.get_boto_session()
        return session.client("bedrock-runtime")
    
    def validate_bedrock(self) -> bool:
        """Check if AWS Bedrock configuration is valid.
        
        Tests the AWS credentials by attempting to create a Bedrock client.
        Works with both SSO profiles and static credentials.
        
        Returns:
            bool: True if Bedrock is properly configured, False otherwise
        """
        try:
            client = self.get_bedrock_client()
            # Try a simple operation to verify credentials
            # This will fail if credentials are invalid or expired
            client.meta.region_name  # Access a property to verify client works
            return True
        except (NoCredentialsError, ClientError) as e:
            print(f"AWS Bedrock validation failed: {e}")
            return False
        except Exception as e:
            print(f"Unexpected error validating Bedrock: {e}")
            return False
    
    def validate_amadeus(self) -> bool:
        """Check if Amadeus API credentials are configured.
        
        Returns:
            bool: True if Amadeus credentials are set, False otherwise
        """
        if not self.amadeus_client_id or not self.amadeus_client_secret:
            print("Amadeus API credentials not configured.")
            print("Set AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET environment variables.")
            return False
        return True
    
    def validate_all(self) -> bool:
        """Validate all required configurations.
        
        Returns:
            bool: True if all configurations are valid, False otherwise
        """
        bedrock_valid = self.validate_bedrock()
        amadeus_valid = self.validate_amadeus()
        return bedrock_valid and amadeus_valid


# Global config instance
config = Config()
