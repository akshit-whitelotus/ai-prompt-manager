"""
auth_service.py
===============
Authentication and user management service.
Responsibilities
----------------
- User registration
- User authentication
- Password management
- Account locking
- User persistence
- Role checking
- Session management
Business Rules
--------------
- Usernames must be unique.
- Passwords are stored only as SHA-256 hashes.
- Accounts are locked after configurable failed login attempts.
- All operations are logged.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from models import User
from utils.constants import (
    DEFAULT_ADMIN_ROLE,
    LOCKOUT_DURATION_MINUTES,
    MAX_LOGIN_ATTEMPTS,
    SESSION_TIMEOUT_MINUTES,
    USER_ROLE,
)
from utils.decorators import log_execution
from utils.exceptions import (
    AuthenticationError,
    PremissionDenied,
    ValidationError,
)
from utils.file_handler import FileHandler
from utils.helpers import Helper
from utils.logger import get_logger
from utils.validators import Validator

logger = get_logger(__name__)

class AuthService:
    """
    Handles all authentication-related operations.
    Responsibilities
    ----------------
    - Register users
    - Authenticate users
    - Manage sessions
    - Change passwords
    - Persist user data
    """
    def __init__(self, users_file: Path,) -> None:
        """
        Initialize the authentication service.
        Args:
            users_file:
                Path to users.json.
        """
        self._users_file = users_file
        self._users: list[User] = []
        self._current_user: User | None = None
        self._load_users()
    def _load_users(self) -> None:
        """
        Load all users from disk.
        """
        if not self._users_file.exists():
            self._users = []
            self._save_users()
            return
        data = FileHandler.read_json(self._users_file)
        self._users = [User.from_dict(item) for item in data]
    def _save_users(self) -> None:
        """
        Persist users to disk.
        """
        FileHandler.write_json(self._users_file,[user.to_dict() for user in self._users], )
    def _find_user(self,username: str,) -> Optional[User]:
        """
        Find a user by username.
        Args:
            username:
                Username to search.
        Returns:
            User if found else None.
        """
        username = username.lower()
        for user in self._users:
            if (user.username.lower()  == username ):
                return user
        return None
    def _user_exists(self,username: str,) -> bool:
        """
        Determine whether a username exists.
        """
        return (self._find_user(username) is not None)
    def _validate_username(self, username: str) -> None:
        """
        Validate username
        Raises:
            ValidationError
        """
        if not Validator.is_valid_username( username ):
            raise ValidationError("Invalid username.")
    def _validate_password(self,password: str, ) -> None:
        """
        Validate password.
        Raises:
            ValidationError
        """
        if not Validator.is_valid_password(password ):
            raise ValidationError("Password does not meet requirements.")
    def _validate_role(self, role: str, ) -> None:
        """
        Validate user role.
        """
        allowed = { USER_ROLE, DEFAULT_ADMIN_ROLE,}
        if role not in allowed:
            raise ValidationError(f"Role must be one of {allowed}")
    @staticmethod
    def _hash_password( password: str,) -> str:
        """
        Hash a password.
        """
        return Helper.hash_password(password )
    @staticmethod
    def _verify_password(password: str, password_hash: str,) -> bool:
        """
        Verify password.
        """
        return Helper.verify_password(password,password_hash,)
    @property
    def current_user(self) -> User | None:
        """
        Return logged-in user.
        """
        return self._current_user
    @property
    def is_authenticated(self) -> bool:
        """
        Whether a user is currently logged in.
        """
        return (self._current_user is not None )
    def require_login(self) -> None:
        """
        Raise AuthenticationError if
        nobody is logged in.
        """
        if not self.is_authenticated:
            raise AuthenticationError("Please login first.")
    def require_admin(self) -> None:
        """
        Ensure current user is admin.
        Raises:
            PermissionDenied
        """
        self.require_login()
        assert self._current_user is not None
        if not self._current_user.is_admin:
            raise PremissionDenied("Administrator privileges required." )
    @log_execution
    def total_users(self) -> int:
        """
        Return total registered users.
        """
        return len(self._users)
    @log_execution
    def list_users(self) -> list[User]:
        """
        Return all registered users.
        Only administrators should call this.
        """
        return list(self._users)
    @log_execution
    def get_user(self, username: str,) -> User:
        """
        Retrieve a user.
        Raises:
            AuthenticationError
        """
        user = self._find_user(username)
        if user is None:
            raise AuthenticationError( "User not found.")
        return user
    @log_execution
    def register_user( self, username: str,  password: str, role: str = USER_ROLE, ) -> User:
        """
        Register a new user.
        Args:
            username:
                Desired username.
            password:
                Plain-text password.
            role:
                User role.
        Returns:
            Newly created User.
        Raises:
            ValidationError:
                Invalid username/password/role.
            AuthenticationError:
                Username already exists.
        """
        username = username.strip()
        self._validate_username(username)
        self._validate_password(password)
        self._validate_role(role)
        if self._user_exists(username):
            raise AuthenticationError(f"User '{username}' already exists." )
        user = User(username=username,password_hash=self._hash_password(password),role=role,)
        self._users.append(user)
        self._save_users()
        logger.info("Registered new user '%s'.", username,)
        return user
    @log_execution
    def login(self, username: str, password: str,) -> User:
        """
        Authenticate a user.
        Args:
            username:
                Username.
            password:
                Plain-text password.
        Returns:
            Logged-in User.
        Raises:
            AuthenticationError
        """
        user = self._find_user(username)
        if user is None:
            raise AuthenticationError("Invalid username or password.")
        if not user.is_active:
            raise AuthenticationError( "Account is disabled.")
        if user.is_locked():
            raise AuthenticationError( "Account is currently locked.")
        if not self._verify_password(password,user.password_hash, ):
            user.register_failed_login(MAX_LOGIN_ATTEMPTS, LOCKOUT_DURATION_MINUTES,)
            self._save_users()
            logger.warning( "Failed login for '%s'. Attempt %d.",username, user.login_attempts, )
            if user.is_locked():
                logger.warning("Account '%s' has been locked.",  username, )
            raise AuthenticationError("Invalid username or password.")
        user.reset_login_attempts()
        user.start_session(SESSION_TIMEOUT_MINUTES)
        self._current_user = user
        self._save_users()
        logger.info("User '%s' logged in.", username, )
        return user
    @log_execution
    def logout(self) -> None:
        """
        Logout the current user.
        """
        self.require_login()
        assert self._current_user is not None
        logger.info(
            "User '%s' logged out.",
            self._current_user.username,
        )
        self._current_user.end_session()
        self._save_users()
        self._current_user = None
    @log_execution
    def session_valid(self) -> bool:
        """
        Determine whether the current
        session is still valid.
        """
        if self._current_user is None:
            return False
        if not self._current_user.session_active():
            self._current_user.end_session()
            self._save_users()
            self._current_user = None
            return False
        return True
    @log_execution
    def refresh_session(self) -> None:
        """
        Refresh the session timeout.
        """
        self.require_login()
        assert self._current_user is not None
        self._current_user.start_session(SESSION_TIMEOUT_MINUTES)
        self._save_users()
    @log_execution
    def deactivate_user( self,username: str,) -> None:
        """
        Disable a user account.
        """
        self.require_admin()
        user = self.get_user(username)
        user.deactivate()
        self._save_users()
        logger.info( "User '%s' deactivated.",username,)
    @log_execution
    def activate_user(self,username: str,) -> None:
        """
        Activate a user account.
        """
        self.require_admin()
        user = self.get_user(username)
        user.activate()
        self._save_users()
        logger.info( "User '%s' activated.",username, )
    @log_execution
    def change_role(self, username: str, new_role: str,) -> None:
        """
        Change a user's role.
        """
        self.require_admin()
        self._validate_role(new_role)
        user = self.get_user(username)
        user.role = new_role
        self._save_users()
        logger.info("Role for '%s' changed to '%s'.", username,new_role, )
    @log_execution
    def is_admin( self, username: str,) -> bool:
        """
        Determine whether the specified
        user is an administrator.
        """
        return self.get_user(username).is_admin
    @log_execution
    def change_password(self,old_password: str, new_password: str,) -> None:
        """
        Change the password for the currently logged-in user.
        Args:
            old_password:
                Existing password.
            new_password:
                New password.
        Raises:
            AuthenticationError:
                If the old password is incorrect.
            ValidationError:
                If the new password does not satisfy the password policy.
        """
        self.require_login()
        assert self._current_user is not None
        if not self._verify_password(old_password,self._current_user.password_hash,):
            raise AuthenticationError(  "Current password is incorrect.")
        self._validate_password(new_password)
        self._current_user.password_hash = self._hash_password( new_password)
        self._save_users()
        logger.info("Password changed for '%s'.",self._current_user.username,)
    @log_execution
    def reset_password(self,username: str, new_password: str,) -> None:
        """
        Reset another user's password.
        Administrator only.
        """
        self.require_admin()
        self._validate_password(new_password)
        user = self.get_user(username)
        user.password_hash = self._hash_password( new_password )
        user.reset_login_attempts()
        self._save_users()
        logger.info("Password reset for '%s'.",username,)
    @log_execution
    def unlock_user(self,username: str,) -> None:
        """
        Unlock a locked account.
        Administrator only.
        """
        self.require_admin()
        user = self.get_user(username)
        user.reset_login_attempts()
        self._save_users()
        logger.info("Unlocked account '%s'.", username,)
    @log_execution
    def delete_user( self, username: str,) -> None:
        """
        Permanently delete a user.
        Administrator only.
        """
        self.require_admin()
        user = self.get_user(username)
        if (self._current_user is not None  and user.user_id == self._current_user.user_id):
            raise AuthenticationError( "You cannot delete your own account." )
        self._users.remove(user)
        self._save_users()
        logger.info( "Deleted user '%s'.",username, )
    @log_execution
    def create_default_admin(self, username: str = "admin",password: str = "Admin@123",) -> None:
        """
        Create the default administrator account.
        This method does nothing if an administrator
        already exists.
        """
        for user in self._users:
            if user.is_admin:
                return
        admin = User(username=username,  password_hash=self._hash_password(password),  role=DEFAULT_ADMIN_ROLE,)
        self._users.append(admin)
        self._save_users()
        logger.info("Default administrator created.")
    @log_execution
    def username_available(self, username: str,) -> bool:
        """
        Determine whether a username is available.
        """
        return not self._user_exists(username)
    @log_execution
    def authenticated_user(self) -> User:
        """
        Return the currently authenticated user.
        Raises:
            AuthenticationError
        """
        self.require_login()
        assert self._current_user is not None
        return self._current_user
    @log_execution
    def all_users(self) -> list[User]:
        """
        Return a copy of all users.
        Administrator only.
        """
        self.require_admin()
        return list(self._users)
    @log_execution
    def total_admins(self) -> int:
        """
        Return the total number of administrators.
        """
        return sum(1 for user in self._users if user.is_admin)
    @log_execution
    def total_regular_users(self) -> int:
        """
        Return the number of non-admin users.
        """
        return sum( 1 for user in self._users if not user.is_admin)
    @log_execution
    def user_exists( self, username: str, ) -> bool:
        """
        Public wrapper around the internal
        user lookup.
        """
        return self._user_exists(username)
    @log_execution
    def save(self) -> None:
        """
        Force persistence of all users.
        """
        self._save_users()