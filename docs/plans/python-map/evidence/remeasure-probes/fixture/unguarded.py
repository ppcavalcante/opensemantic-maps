# no zipfile import: the import branch must not fire
def by_name(z):
    return z.namelist()  # EXPECT zipfile.ZipFile.namelist call import NO-MATCH
