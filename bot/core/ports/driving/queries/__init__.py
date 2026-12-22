"""Queries: driving ports for the use cases that only read.

A query never changes anything, so it is safe to run at any time, for example
to draw a panel. It returns read models (frozen dataclasses defined with its
port), not domain entities.
"""
