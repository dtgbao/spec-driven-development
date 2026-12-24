class AssetError(Exception):
    """A request that the gallery refuses. The text goes to the staff member."""


class NotFound(AssetError):
    """No such asset for this staff member. It does not tell if another person has it."""
