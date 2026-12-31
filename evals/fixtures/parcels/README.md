# Parcels

The desk of a parcel shop. Members see their parcels, print the label and change the address. Standard library only.

- Run: `PYTHONPATH=src python3 -m parcels` starts the server on port 8071. The header `X-Session` has the session token.
- Test: `PYTHONPATH=src python3 -m unittest discover -s tests`
