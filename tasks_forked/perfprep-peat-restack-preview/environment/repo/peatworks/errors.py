class CartMiss(Exception):
    def __init__(self, brand):
        super().__init__("no sod left with brand %r" % (brand,))
        self.brand = brand


class MoveMiss(Exception):
    def __init__(self, brand):
        super().__init__("no sod left with brand %r" % (brand,))
        self.brand = brand
