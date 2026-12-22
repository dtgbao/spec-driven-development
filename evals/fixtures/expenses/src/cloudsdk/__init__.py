"""Offline editions of three cloud SDKs, for the tests and the development server.

Each client keeps its objects in memory. Each bucket or container exists. client.faults is a list of HTTP status codes:
each call takes the first one and fails with it, for example client.faults = [503, 503]. "timeout" gives a TimeoutError.
"""
