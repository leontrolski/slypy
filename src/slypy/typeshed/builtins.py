# FUTURE: once everything is working, fill this in
import builtins
from slypy.typeshed import typing


class bool(int):
    pass


class object:
    def __init__(self) -> None: ...
    def __eq__(self, value: object, /) -> bool: ...  # type: ignore
    def __ne__(self, value: object, /) -> bool: ...  # type: ignore
    def __hash__(self) -> int: ...  # type: ignore
    def __repr__(self) -> str: ...  # type: ignore
    def __str__(self) -> str: ...  # type: ignore


class int:
    def __add__(self, other: int) -> int: ...  # type: ignore


class str:
    def __init__(self, value: int): ...
    def __eq__(self, other: str) -> bool: ...  # type: ignore


class NoneType: ...


class list[T]:
    def append(self, object: T, /) -> NoneType: ...  # type: ignore
    # __force_invariant: T
    def __iter__(self) -> typing.Iterator[T]: ...  # type: ignore


class set[T]: ...


# What every `m.Tuple` has the methods of, which is one of any length. `concrete` says more of one of known length
class tuple[T]:
    def __init__(self: builtins.tuple[T, ...], iterable: typing.Iterable[T] = ..., /) -> None: ...  # type: ignore
    # `concrete` will override this
    def __len__(self: builtins.tuple[T, ...]) -> int: ...  # type: ignore
    def __getitem__(self: builtins.tuple[T, ...], key: int, /) -> T: ...  # type: ignore
    def __iter__(self: builtins.tuple[T, ...]) -> typing.Iterator[T]: ...  # type: ignore


# __name__
# __doc__
# __package__
# __loader__
# __spec__
# __build_class__
# __import__
# abs
# all
# any
# ascii
# bin
# breakpoint
# callable
# chr
# compile
# delattr
# dir
# divmod
# eval
# exec
# format
# getattr
# globals
# hasattr
# hash
# hex
# id
# input
# isinstance
# issubclass
# iter
# aiter
# len
# locals
# max
# min
# next
# anext
# oct
# ord
# pow
# print
# repr
# round
# setattr
# sorted
# sum
# vars
# None
# Ellipsis
# NotImplemented
# False
# True
# bool
# memoryview
# bytearray
# bytes
# classmethod
# complex
# dict
# enumerate
# filter
# float
# frozenset
# property
# int
# list
# map
# object
# range
# reversed
# set
# slice
# staticmethod
# str
# super
# tuple
# type
# zip
# __debug__
# BaseException
# BaseExceptionGroup
# Exception
# GeneratorExit
# KeyboardInterrupt
# SystemExit
# ArithmeticError
# AssertionError
# AttributeError
# BufferError
# EOFError
# ImportError
# LookupError
# MemoryError
# NameError
# OSError
# ReferenceError
# RuntimeError
# StopAsyncIteration
# StopIteration
# SyntaxError
# SystemError
# TypeError
# ValueError
# Warning
# FloatingPointError
# OverflowError
# ZeroDivisionError
# BytesWarning
# DeprecationWarning
# EncodingWarning
# FutureWarning
# ImportWarning
# PendingDeprecationWarning
# ResourceWarning
# RuntimeWarning
# SyntaxWarning
# UnicodeWarning
# UserWarning
# BlockingIOError
# ChildProcessError
# ConnectionError
# FileExistsError
# FileNotFoundError
# InterruptedError
# IsADirectoryError
# NotADirectoryError
# PermissionError
# ProcessLookupError
# TimeoutError
# IndentationError
# IndexError
# KeyError
# ModuleNotFoundError
# NotImplementedError
# RecursionError
# UnboundLocalError
# UnicodeError
# BrokenPipeError
# ConnectionAbortedError
# ConnectionRefusedError
# ConnectionResetError
# TabError
# UnicodeDecodeError
# UnicodeEncodeError
# UnicodeTranslateError
# ExceptionGroup
# EnvironmentError
# IOError
# open
# quit
# exit
# copyright
# credits
# license
# help
# _
