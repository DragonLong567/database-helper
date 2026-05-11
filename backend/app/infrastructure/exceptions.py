class BusinessException(Exception):
    def __init__(self, msg: str, code: int = 1):
        self.msg = msg
        self.code = code
        super().__init__(msg)