// S33 (C43): a use whose name token differs from its value text is `escaped-spelling`, no site
public static class Escaped
{
    public static string M(string p) => System.IO.Path.@GetFileName(p);
    public static bool N(string p) => System.IO.Directory.Exists(p);
}
