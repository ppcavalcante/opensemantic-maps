"""php-map slice 15: the alternatives measured both ways (judgement calls 4-8), as scratch entries."""
A = []
def e(api, role, facet, args, note):
    A.append({"api": api, "role": role, "facet": facet, "args": args, "note": note})
for f in "is_numeric is_int is_integer is_long is_float is_double is_string is_array is_bool is_null is_scalar".split():
    e(f"standard.{f}", "sanitizer", "allowlist", [0], "ALT type check")
for f in "ctype_alnum ctype_alpha ctype_cntrl ctype_digit ctype_graph ctype_lower ctype_print ctype_punct ctype_space ctype_upper ctype_xdigit".split():
    e(f"ctype.{f}", "sanitizer", "allowlist", [0], "ALT type check")
for f in "in_array array_search array_key_exists key_exists array_keys".split():
    e(f"standard.{f}", "sanitizer", "allowlist", [0], "ALT membership")
e("standard.array_map", "sink", "reflection", [0], "ALT callback")
for f in "array_filter array_walk array_walk_recursive array_reduce usort uasort uksort array_find array_find_key array_any array_all".split():
    e(f"standard.{f}", "sink", "reflection", [1], "ALT callback")
e("SPL.iterator_apply", "sink", "reflection", [1], "ALT callback")
e("SPL.CallbackFilterIterator", "sink", "reflection", [1], "ALT callback")
e("SPL.RecursiveCallbackFilterIterator", "sink", "reflection", [1], "ALT callback")
e("standard.boolval", "sanitizer", "type-coerce", [0], "ALT boolval")
e("mbstring.mb_check_encoding", "sanitizer", "allowlist", [0], "ALT check")
ALT_ENTRIES = A
