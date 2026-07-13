"""
user.py
=======

User model for the AI Prompt Management System.

The User model represents an application user and stores
authentication, authorization, profile, and session-related data.

Business logic such as registration, login, and password changes
belongs in auth_service.py.
"""

from __future__ import annotations
from dataclasses import asdict,dataclass,field
from datetime import datetime,timedelta
from utils.constants import USER_ROLE
from utils.helpers import Helper

@dataclass(slots=True)
class User:
    """
    Represents an application user.
    Attributes:
        user_id:
            Unique UUID.
        username:
            Unique username.
        password_hash:
            SHA-256 password hash.
        role:
            Admin/User.
        created_at:
            Account creation timestamp.
        last_login:
            Last successful login timestamp.
        login_attempts:
            Current failed login attempts.
        locked_until:
            Account lock expiration timestamp.
        is_active:
            Whether account is enabled.
        session_token:
            Current session identifier.
        session_expiry:
            Session expiration timestamp.
    """
    username:str
    password_hash:str

    role:str = USER_ROLE
    user_id:str = field(default_factory=Helper.generate_uuid)
    created_at: str=field(default_factory=Helper.current_timestamp)
    last_login:str | None =None
    login_attempts: int =0
    locked_until : str | None = None
    is_active: bool = True
    session_token : str | None= None
    session_expiry: str | None =None

    def start_session(self,timeout_minutes:int,)-> str:
        """
        Create a new session.
        Args:
            timeout_minutes:
                Session duration.
        Returns:
            Session token.
        """ 
        self.session_token=Helper.generate_uuid()
        expiry=(datetime.now() +timedelta(minutes=timeout_minutes))
        self.session_expiry=expiry.strftime("%Y-%m-%d %H:%M:%S")
        self.last_login=(Helper.current_timestamp())
        self.login_attempts=0
        self.locked_until=None
        return self.session_token
    def end_session(self)-> None:
        """
        Destroy the current session.
        """
        self.session_token=None
        self.session_expiry=None
    def session_active(self)->bool:
        """
        Determine whether the current session
        is still valid.
        """
        if(self.session_expiry is None or self.session_token is None):
            return False
        expiry=datetime.strptime(self.session_expiry,"%Y-%m-%d %H:%M:%S",)
        return datetime.now() < expiry
    
    def register_failed_login(self,max_attempts:int,lock_minutes:int)-> None :
        """
        Register a failed login attempt.
        Automatically locks the account if
        the threshold is exceeded.
        """
        self.login_attempts +=1
        if (self.login_attempts >=max_attempts ):
            unlock=(datetime.now() + timedelta(minutes=lock_minutes))
            self.locked_until=unlock.strftime("%Y-%m-%d %H:%M:%S")
    def reset_login_attempts(self,)-> None:
        """
        Reset failed login count.
        """
        self.login_attempts = 0
        self.locked_until = None
    def is_locked(self) -> bool:
        """
        Determine whether the account
        is currently locked.
        """
        if self.locked_until is None:
            return False
        unlock = datetime.strptime(self.locked_until,"%Y-%m-%d %H:%M:%S",)
        return datetime.now() < unlock
    def deactivate(self) -> None:
        """
        Disable account.
        """
        self.is_active = False
    def activate(self) -> None:
        """
        Enable account.
        """
        self.is_active = True
    def to_dict(self) -> dict:
        """
        Convert model to dictionary.

        Returns:
            Serializable dictionary.
        """
        return asdict(self)
    @classmethod
    def from_dict( cls,data: dict,) -> "User":
        """
        Create a User instance from
        a dictionary.
        Args:
            data:
                User dictionary.
        Returns:
            User object.
        """
        return cls(**data)
    @property
    def is_admin(self) -> bool:
        """
        Whether the user is an administrator.
        """
        return self.role.lower() == "admin"
    @property
    def has_active_session(self) -> bool:
        """
        Convenience property.
        """
        return self.session_active()
    def __str__(self) -> str:
        """
        Friendly representation.
        """
        return (f"{self.username}"f" ({self.role})")
    def __repr__(self) -> str:
        """
        Developer representation.
        """
        return ("User(" f"user_id={self.user_id!r}, " f"username={self.username!r}, "f"role={self.role!r})")