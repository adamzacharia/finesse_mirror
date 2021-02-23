from functools import reduce


class FakeModel:
    """Fake model object for testing compilation."""

    def __init__(self):
        self.items = []
        # List for functions to write data into to test that they work.
        self.semaphores = []

    def add(self, item):
        self.items.append(item)

    def reduce_get_attr(self, attr):
        return self._do_reduce_attr(attr.split("."))

    def reduce_set_attr(self, attr, value):
        attrs = attr.split(".")
        setattr(
            self._do_reduce_attr(attrs[:-1]), attrs[-1], value,
        )

    def _do_reduce_attr(self, attrs):
        return reduce(getattr, attrs, self)

    def __getattr__(self, attr):
        for item in self.items:
            if item.name == attr:
                return item
        raise AttributeError(f"no attribute '{attr}' exists in {self}")
