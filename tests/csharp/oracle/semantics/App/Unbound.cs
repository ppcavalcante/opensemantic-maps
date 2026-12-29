// S36 (C45, C50): an unbound member, one named like a surface member, and a cascade counted once
using System.IO;

public static class Unbound
{
    public static void M(Stream s)
    {
        var a = s.NoSuchMember;
        var b = s.ReadAllText("x");
        var c = s.NoSuchMember2.Deeper.Deepest();
    }
}
