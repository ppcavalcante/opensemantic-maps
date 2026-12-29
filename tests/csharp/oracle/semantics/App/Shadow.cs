// S33 (C43): a corpus declaration of a surface full name is `shadowed`, and a use of it no site
namespace System.IO
{
    public static class File
    {
        public static string ReadAllText(string p) => p;
    }
}

namespace Uses
{
    public static class UseShadow
    {
        public static string M() => System.IO.File.ReadAllText("x");
    }
}
