from fastapi import Query


class PaginationParams:
    def __init__(
        self,
        offset: int = Query(0, ge=0),
        limit: int = Query(50, ge=1, le=100),
    ):
        self.offset = offset
        self.limit = limit
