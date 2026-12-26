import optparse
import os


class C:
    pass


def main(values: optparse.Values, opt: optparse.Option) -> None:
    print(values.cache_dir)
    print(C().__class__)
    print(opt._long_opts)
    os._exit(0)
