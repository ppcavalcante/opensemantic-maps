# B5: a str bound from a method constructor (`fh.read()`, io.TextIOBase.read,
# returns=builtins.str). C44 guards a method-constructor branch by the method's
# module (`io`); this file, like most real code using open(), never imports io.
def b5(p):
    with open(p) as fh:
        data = fh.read()
    data.split(",")  # T7 B5-builtin-method-ctor NO-MATCH ctor-builtins-str-split-via-read
