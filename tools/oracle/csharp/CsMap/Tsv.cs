// C44: the one writer of our tool's TSV. A field holding a tab, CR, LF or any character Python's
// str.isprintable() rejects, as the readers (csdeps.parse_projects, recall) test it, is refused
// (exit 2), never written: Unicode category Cc, Cf, Zl, Zp, Zs other than U+0020, Co, Cn, and
// any surrogate (a character outside the BMP is escaped as its two halves). Lines end in LF,
// UTF-8 with no BOM. Cn is .NET's table: a character assigned in a later Unicode than .NET's or
// Python's can still differ.
using System;
using System.Globalization;
using System.IO;
using System.Text;

namespace CsMap;

sealed class Tsv : IDisposable
{
    readonly StreamWriter w;

    public Tsv(string path)
    {
        w = new StreamWriter(new FileStream(path, FileMode.CreateNew, FileAccess.Write), new UTF8Encoding(false));
        w.NewLine = "\n";
    }

    public static bool Clean(string s)
    {
        foreach (var c in s)
        {
            var cat = char.GetUnicodeCategory(c);
            if (cat is UnicodeCategory.Control or UnicodeCategory.Format or UnicodeCategory.LineSeparator
                or UnicodeCategory.ParagraphSeparator or UnicodeCategory.Surrogate or UnicodeCategory.PrivateUse
                or UnicodeCategory.OtherNotAssigned || (cat == UnicodeCategory.SpaceSeparator && c != ' ')) return false;
        }
        return true;
    }

    // a diagnostic's text with each refused character as \uXXXX
    public static string Escape(string s)
    {
        if (Clean(s)) return s;
        var b = new StringBuilder();
        foreach (var c in s) b.Append(Clean(c.ToString()) ? c.ToString() : $"\\u{(int)c:x4}");
        return b.ToString();
    }

    public void Row(params string[] fields)
    {
        foreach (var f in fields)
            if (f == null || !Clean(f)) throw new Refusal(2, "a TSV field holding a refused character (C44): " + Escape(f ?? "null"));
        w.Write(string.Join('\t', fields));
        w.Write('\n');
    }

    public void Dispose() => w.Dispose();
}
