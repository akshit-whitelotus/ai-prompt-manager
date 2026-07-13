"""
logger.py
~~~~~~~~~

Centralized logging configuration for the AI Prompt Management System.

Features
--------
- Singleton logger
- Console + file logging
- Automatic log directory creation
- Configurable log level
- Rotating file support (optional)
- Exception logging helper
- Execution timing support
"""

from __future__ import annotations

import logging
import logging.handlers
from pathlib import Path
from typing import Optional
from utils.constants import (
    CONFIG_FILE,
    LOG_DIR,
    LOG_FILE,
    LOG_FORMAT
)
from utils.exceptions import ConfigurationError
import json

class LoggerManager:
    """
    Singleton class responsible for creating and managing
    the application logger.
    """
    _logger:Optional[logging.Logger]=None

    @classmethod
    def get_logger(cls,name:str = "AI_PROMPT_MANAGER")->logging.Logger:
        """
        Returns a configured logger instance.

        Parameters
        ----------
        name : str
            Logger name.

        Returns
        -------
        logging.Logger
        """
        if cls._logger is None:
            cls._logger=cls._create_logger(name)
        return cls._logger
    @ staticmethod
    def _load_log_level() -> int:
        """
        Load logging level from config.json.
        Returns
        -------
        int
            Logging module level.
        """
        try:
            if CONFIG_FILE.exists():
                with CONFIG_FILE.open("r",encoding="utf-8") as file:
                    config=json.load(file)
                    level=(config.get("logging",{}).get("level","INFO").upper())
                    return getattr(logging,level,logging.INFO)
        except Exception as exc:
            raise ConfigurationError(f"Unable to read logging configuration:{exc}") from exc
        return logging.INFO
    @ classmethod
    def _create_logger(cls,name:str) -> logging.Logger:
        """
        Create and configure logger.
        Parameters
        ----------
        name : str
        Returns
        -------
        logging.Logger
        """
        LOG_DIR.mkdir(parents=True,exist_ok=True)
        logger=logging.getLogger(name)
        if logger.handlers:
            return logger
        logger.setLevel(cls._load_log_level())
        formatter=logging.Formatter(LOG_FORMAT)

        file_handler=logging.FileHandler(LOG_FILE,encoding="utf-8")
        file_handler.setFormatter(formatter)

        console_handler=logging.StreamHandler()
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

        logger.propagate=False
        return   logger
logger=LoggerManager.get_logger()

def get_logger(name: str = "AI_PROMPT_MANAGER") -> logging.Logger:
    """
    Module-level convenience wrapper around LoggerManager.get_logger.

    This allows other modules to simply do:
        from utils.logger import get_logger
        logger = get_logger(__name__)
    """
    return LoggerManager.get_logger(name)

def log_exception(exception:Exception,message:str|None=None,) -> None:
    """
    Log an exception with traceback.
    Parameters
    ----------
    exception : Exception
        Exception instance.
    message : str | None
        Optional custom message.
    """
    if message:
        logger.exception("%s|%s",message,exception,)
    else:
        logger.exception(exception)

def log_info(message:str)->None:
    """
    Log INFO message.
    """
    logger.info(message)
def log_warning(message:str)->None:
    """
    Log WARNING message.
    """
    logger.warning(message)
def log_debug(message:str)->None:
    """
    Log DEBUG message.
    """
    logger.debug(message)
def log_error(message:str)->None:
    """
    Log ERROR message.
    """
    logger.error(message)
def log_critical(message:str)->None:
    """
    Log CRITICAL message.
    """
    logger.critical(message)