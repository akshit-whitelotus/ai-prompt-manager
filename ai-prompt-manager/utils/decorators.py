"""
decorators.py
=============

Reusable decorators for the AI Prompt Management System.

This module provides decorators for:

- Logging function calls
- Measuring execution time
- Handling exceptions
- Role-based authorization
- Login/session validation
- Confirmation before destructive operations

These decorators are generic and reusable across services.
"""

from __future__ import annotations
import functools
import time
from collections.abc import Callable
from typing import Any,ParamSpec,TypeVar

from utils.logger import(
    log_debug,
    log_error,
    log_info

)
from utils.exceptions import(
    AuthenticationError,
    PremissionDenied
)
P=ParamSpec("P")
R=TypeVar("R")

def log_execution(func:Callable[P,R])->Callable[P,R]:
    """
    Log function execution details.
    Logs:
    - Function name
    - Arguments (excluding `self`)
    - Execution time
    - Success/Failure
    Args:
        func: Function to decorate.
    Returns:
        Wrapped callable.
    """
    @functools.wraps(func)
    def wrapper(*args : P.args,**kwargs:P.kwargs)->R:
        start_time=time.perf_counter()
        function_name=func.__qualname__
        arguments=[]
        if len(args) > 1:
            arguments.extend(repr(arg) for arg in args[1:])
        elif len(args)==1:
            arguments.extend(repr(arg) for arg in args)
        if kwargs:
            arguments.extend(f"{key}={value!r}" for key,value in kwargs.items())
        log_info(f"Started:{function_name}"  f"Args:{', '.join(arguments) if arguments else None}")
        try:
            result=func(*args,**kwargs)
            elapsed=time.perf_counter()-start_time
            log_info(f"Completed:{function_name}" f"({elapsed:.4f}s)")
            return result
        except Exception as exc :
            elapsed=time.perf_counter()-start_time
            log_error(f"Completed:{function_name}" f"({elapsed:.4f}s)" f"| Exception : {exc}")
            raise
    return wrapper
def handle_exception(*exception_types:type[Exception],) -> Callable[[Callable[P,R]], Callable[P,R]]:
    """
    Decorator factory for standardized exception logging.
    Example:
        @handle_exceptions(ValidationError, PromptError)
    Args:
        *exception_types:
            Exception types to catch and log.
    Returns:
        Decorated function.
    """ 
    def decorator(func:Callable[P,R])-> Callable[P,R]:
        @functools.wraps(func)
        def wrapper(*args:P.args, **kwargs:P.kwargs) -> R:
            try:
                return func(*args,**kwargs)
            except exception_types as exc:
                log_error(f"{func.__qualname__}: {exc}")
                raise
        return wrapper
    return decorator
def require_login(func:Callable[P,R])-> Callable[P,R]:
    """
    Ensure an authenticated session exists.
    The decorated class must expose:
        self.current_user
    Raises:
        AuthenticationError
    """
    @functools.wraps(func)
    def wrapper(*args:P.args,**kwargs:P.kwargs) -> R:
        if not args:
            raise AuthenticationError()
        instance=args[0]
        current_user=getattr(instance,"current_user",None,)
        if current_user is None:
            raise AuthenticationError("Please Login First.")
        return func(*args,**kwargs)
    return wrapper

def required_role(*allowed_roles:str,)-> Callable[[Callable[P,R]],Callable[P,R]]:
    """
    Restrict access based on user role.
    The decorated object must contain:
        self.current_user.role
    Args:
        *allowed_roles:
            Roles permitted to execute the method.
    """
    def decorator(func:Callable[P,R])-> Callable[P,R]:
        @functools.wraps(func)
        def wrapper(*args:P.args,**kwargs:P.kwargs) -> R:
            if not args:
                raise PremissionDenied()
            instance=args[0]
            user=getattr(instance,"current_user",None)
            if user is None:
                raise AuthenticationError("Please Login First")
            role=getattr(user,"role",None)
            if role not in allowed_roles:
                raise PremissionDenied(f"{role} is not allowed to perform this action. ")
            return func(*args,**kwargs)
        return wrapper
    return decorator
def confirm_action(message:str) -> Callable[[Callable[P,R]] ,Callable[P,R]]:
    """
    Ask for user confirmation before executing
    destructive operations.
    Example:
        @confirm_action("Delete prompt?")
        def delete_prompt(...):
    Args:
        message:
            Confirmation message.
    """
    def decorator(func:Callable[P,R])->Callable[P,R]:

        @functools.wraps(func)
        def wrapper(*args:P.args,**kwargs:P.kwargs) -> R:
            answer=input(f"{message} (y/n): ")
            if answer not in ("y","yes"):
                raise PremissionDenied("Operation Cancelled by user.")
            return func(*args,**kwargs)
        return wrapper
    return decorator
def benchmark(func: Callable[P, R]) -> Callable[P, R]:
    """
    Benchmark a function.

    Unlike log_execution(), this decorator
    only reports execution time.

    Useful for search, import and export services.
    """

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:

        start = time.perf_counter()

        result = func(*args, **kwargs)

        elapsed = time.perf_counter() - start

        log_debug(
            f"{func.__qualname__} "
            f"executed in "
            f"{elapsed:.6f} seconds."
        )

        return result

    return wrapper