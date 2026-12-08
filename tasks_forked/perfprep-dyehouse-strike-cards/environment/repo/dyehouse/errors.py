class UnknownHouse(KeyError):
    def __init__(self, house_id: str) -> None:
        super().__init__(house_id)
        self.house_id = house_id


class UnknownShade(KeyError):
    def __init__(self, shade: str, house_id: str) -> None:
        super().__init__(shade)
        self.shade = shade
        self.house_id = house_id
