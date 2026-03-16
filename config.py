
import os
from typing import Optional
import logging
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Config:
    # Load environment variables from .env file
    try:
        load_dotenv()
        logger.info("Environment variables loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load environment variables: {e}")
        raise

    # Database configuration
    DB_USER = os.getenv('DB_USER', 'postgres')
    DB_PASSWORD = os.getenv('DB_PASSWORD', 'postgres')
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = os.getenv('DB_PORT', '5432')
    DB_NAME = os.getenv('DB_NAME', 'promptforge')

    # OpenAI configuration
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    OPENAI_DEFAULT_MODEL = os.getenv('OPENAI_DEFAULT_MODEL', 'gpt-3.5-turbo')

    # Application configuration
    TEMPLATES_DIR = os.getenv('TEMPLATES_DIR', 'templates')
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    # API server configuration
    API_HOST = os.getenv('API_HOST', '127.0.0.1')
    try:
        API_PORT = int(os.getenv('API_PORT', '8000'))
    except ValueError:
        logger.error(f"Invalid API port: {os.getenv('API_PORT')}. Using default 8000.")
        API_PORT = 8000

    # SMTP configuration
    SMTP_SERVER = os.getenv('SMTP_SERVER')
    SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
    SMTP_USERNAME = os.getenv('SMTP_USERNAME')
    SMTP_PASSWORD = os.getenv('SMTP_PASSWORD')
    SMTP_FROM = os.getenv('SMTP_FROM')
    SMTP_USE_TLS = os.getenv('SMTP_USE_TLS', 'true').lower() == 'true'

    @classmethod
    def initialize(cls):
        """Initialize and validate configuration"""
        if not cls.validate_config():
            raise ValueError("Invalid configuration. Please check your environment variables.")
        cls.set_log_level()
        return cls

    @classmethod
    def validate_config(cls) -> bool:
        """Validate required configuration values"""
        required_vars = [
            ('DB_USER', cls.DB_USER),
            ('DB_PASSWORD', cls.DB_PASSWORD),
            ('DB_HOST', cls.DB_HOST),
            ('DB_PORT', cls.DB_PORT),
            ('DB_NAME', cls.DB_NAME),
            ('OPENAI_API_KEY', cls.OPENAI_API_KEY)
        ]

        missing_vars = [var_name for var_name, var_value in required_vars if not var_value]

        if missing_vars:
            logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
            return False

        # Validate database port
        try:
            db_port = int(cls.DB_PORT)
            if db_port <= 0 or db_port > 65535:
                logger.error(f"Invalid database port number: {db_port}")
                return False
        except ValueError:
            logger.error(f"Database port must be a number: {cls.DB_PORT}")
            return False
            
        # Validate API port
        try:
            api_port = int(cls.API_PORT)
            if api_port <= 0 or api_port > 65535:
                logger.error(f"Invalid API port number: {api_port}")
                return False
        except ValueError:
            logger.error(f"API port must be a number: {cls.API_PORT}")
            return False

        return True

    @classmethod
    def get_database_url(cls) -> str:
        """Get the database URL with proper validation"""
        if not cls.validate_config():
            raise ValueError("Invalid configuration. Please check your environment variables.")

        try:
            url = f"postgresql://{cls.DB_USER}:{cls.DB_PASSWORD}@{cls.DB_HOST}:{cls.DB_PORT}/{cls.DB_NAME}"
            logger.info(f"Database URL constructed successfully for {cls.DB_HOST}:{cls.DB_PORT}/{cls.DB_NAME}")
            return url
        except Exception as e:
            logger.error(f"Failed to construct database URL: {e}")
            raise

    @classmethod
    def get_openai_api_key(cls) -> str:
        """Get the OpenAI API key with validation"""
        if not cls.OPENAI_API_KEY:
            logger.error("OpenAI API key is not set")
            raise ValueError("OpenAI API key is required")
        return cls.OPENAI_API_KEY

    @classmethod
    def get_templates_dir(cls) -> str:
        """Get the templates directory path with validation"""
        templates_dir = cls.TEMPLATES_DIR
        if not os.path.exists(templates_dir):
            try:
                os.makedirs(templates_dir)
                logger.info(f"Created templates directory: {templates_dir}")
            except Exception as e:
                logger.error(f"Failed to create templates directory: {e}")
                raise
        return templates_dir

    @classmethod
    def set_log_level(cls) -> None:
        """Set the logging level from configuration"""
        try:
            log_level = getattr(logging, cls.LOG_LEVEL.upper())
            logging.getLogger().setLevel(log_level)
            logger.info(f"Log level set to: {cls.LOG_LEVEL}")
        except AttributeError:
            logger.warning(f"Invalid log level: {cls.LOG_LEVEL}. Using default: INFO")
            logging.getLogger().setLevel(logging.INFO)